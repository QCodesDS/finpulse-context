"""Batch Grounded AI Financial Briefs (Optional Gemini Free Tier + Guardrail + Deterministic)."""

from __future__ import annotations

import json
from typing import Any

import httpx
import structlog

from ai_context.guardrail import verify_brief_grounding
from lakehouse.serving_schema import CompanyBriefRow, PeerCompanyRow

logger = structlog.get_logger(__name__)

GEMINI_API_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
)


def _fmt_scale_vi(peer: PeerCompanyRow) -> str:
    if peer.market == "VN" and peer.revenue_vnd_bn is not None:
        if peer.revenue_vnd_bn >= 1000:
            return f"{peer.revenue_vnd_bn / 1000:.1f} nghìn tỷ VND"
        return f"{peer.revenue_vnd_bn:,.0f} tỷ VND"
    if peer.revenue_usd_m is not None:
        return f"{peer.revenue_usd_m / 1000:.1f} tỷ USD"
    return "đang cập nhật"


def _fmt_scale_en(peer: PeerCompanyRow) -> str:
    if peer.market == "VN" and peer.revenue_vnd_bn is not None:
        return f"VND {peer.revenue_vnd_bn / 1000:.1f}T (~${(peer.revenue_usd_m or 0) / 1000:.2f}B)"
    if peer.revenue_usd_m is not None:
        return f"${peer.revenue_usd_m / 1000:.1f}B"
    return "N/A"


def build_deterministic_brief(peer: PeerCompanyRow) -> CompanyBriefRow:
    """Build a 100% audited, investor-friendly bilingual brief directly from Gold Mart numbers."""
    fy = peer.latest_fiscal_year
    rev_vi = _fmt_scale_vi(peer)
    rev_en = _fmt_scale_en(peer)
    growth = peer.revenue_yoy_growth_pct
    roe = peer.roe_pct
    net_m = peer.net_margin_pct
    dte = peer.debt_to_equity
    fcf_m = peer.fcf_margin_pct

    # Strengths & Risks lists (grounded strictly in Gold metrics)
    strengths_vi: list[str] = []
    strengths_en: list[str] = []
    risks_vi: list[str] = []
    risks_en: list[str] = []

    if growth is not None:
        if growth >= 10.0:
            strengths_vi.append(
                f"Doanh thu năm {fy} tăng trưởng mạnh +{growth:.1f}% so với năm trước."
            )
            strengths_en.append(f"Strong FY{fy} revenue expansion of +{growth:.1f}% YoY.")
        elif growth < 0.0:
            risks_vi.append(f"Doanh thu năm {fy} giảm {growth:.1f}% so với năm trước.")
            risks_en.append(f"FY{fy} revenue contracted by {growth:.1f}% YoY.")

    if roe is not None:
        if roe >= 15.0:
            strengths_vi.append(f"Hiệu quả sinh lời trên vốn chủ (ROE) đạt mức cao {roe:.1f}%.")
            strengths_en.append(f"High capital efficiency with ROE at {roe:.1f}%.")
        elif roe < 8.0:
            risks_vi.append(f"ROE ở mức khiêm tốn ({roe:.1f}%), cần theo dõi biên lợi nhuận.")
            risks_en.append(f"Modest ROE ({roe:.1f}%) warrants margin monitoring.")

    if peer.entity_type == "CORPORATE":
        if fcf_m is not None and fcf_m >= 10.0:
            strengths_vi.append(f"Tạo dòng tiền tự do khỏe, chiếm {fcf_m:.1f}% doanh thu.")
            strengths_en.append(f"Healthy free cash flow conversion at {fcf_m:.1f}% of revenue.")
        elif fcf_m is not None and fcf_m < 0.0:
            risks_vi.append(f"Dòng tiền tự do âm ({fcf_m:.1f}% doanh thu) do chi đầu tư lớn.")
            risks_en.append(f"Negative free cash flow margin ({fcf_m:.1f}%) amid heavy capex.")

        if dte is not None and dte > 2.2:
            risks_vi.append(f"Đòn bẩy nợ phải trả / vốn chủ khá cao ({dte:.2f}x).")
            risks_en.append(f"Elevated liabilities-to-equity leverage ({dte:.2f}x).")
        elif dte is not None and dte <= 1.0:
            strengths_vi.append(f"Cơ cấu bảng cân đối an toàn với nợ/vốn chủ thấp ({dte:.2f}x).")
            strengths_en.append(
                f"Conservative balance sheet with liabilities/equity at {dte:.2f}x."
            )
    elif peer.roa_pct is not None and peer.roa_pct >= 1.2:
        strengths_vi.append(f"Chất lượng sinh lời tài sản ngân hàng tốt (ROA {peer.roa_pct:.2f}%).")
        strengths_en.append(f"Strong bank asset profitability with ROA at {peer.roa_pct:.2f}%.")

    if peer.material_restatements > 0:
        risks_vi.append(
            f"Lịch sử có {peer.material_restatements} lần điều chỉnh hồi tố đáng kể (≥5%)."
        )
        risks_en.append(
            f"{peer.material_restatements} material historical filing restatements (≥5%) detected."
        )
    elif peer.total_restatements == 0:
        strengths_vi.append("Chưa ghi nhận điều chỉnh hồi tố bất thường trong các kỳ đã theo dõi.")
        strengths_en.append("Clean bitemporal audit with 0 material restatements detected.")

    if not strengths_vi:
        strengths_vi.append(
            f"Điểm sức khỏe tài chính đạt {peer.financial_health_score}/100 ({peer.health_grade})."
        )
        strengths_en.append(
            f"Audited health score stands at {peer.financial_health_score}/100 "
            f"({peer.health_grade})."
        )
    if not risks_vi:
        risks_vi.append("Chưa phát hiện cảnh báo rủi ro kế toán lớn trong kỳ báo cáo mới nhất.")
        risks_en.append("No major balance-sheet or accounting flags in the latest filing.")

    growth_vi = f" ({growth:+.1f}% YoY)" if growth is not None else ""
    growth_en = f" ({growth:+.1f}% YoY)" if growth is not None else ""
    margin_vi = f", biên lợi nhuận ròng {net_m:.1f}%" if net_m is not None else ""
    margin_en = f", {net_m:.1f}% net margin" if net_m is not None else ""
    roe_vi = f" và ROE {roe:.1f}%" if roe is not None else ""
    roe_en = f" and {roe:.1f}% ROE" if roe is not None else ""

    summary_vi = (
        f"Năm tài chính {fy}, {peer.company_name_vi} ({peer.ticker}) ghi nhận doanh thu {rev_vi}"
        f"{growth_vi}{margin_vi}{roe_vi}. Điểm sức khỏe tài chính tổng hợp đạt "
        f"{peer.financial_health_score}/100."
    )
    summary_en = (
        f"In FY{fy}, {peer.company_name} ({peer.ticker}) posted {rev_en} revenue"
        f"{growth_en}{margin_en}{roe_en}, achieving an audited Financial Health Score of "
        f"{peer.financial_health_score}/100."
    )

    citation = (
        f"{peer.accounting_standard} · {peer.latest_accession_number} "
        f"(filed {peer.latest_filed_date})"
    )

    return CompanyBriefRow(
        ticker=peer.ticker,
        generation_mode="deterministic_audited",
        guardrail_passed=True,
        summary_vi=summary_vi,
        summary_en=summary_en,
        strengths_vi=strengths_vi[:3],
        strengths_en=strengths_en[:3],
        risks_vi=risks_vi[:3],
        risks_en=risks_en[:3],
        citation=citation,
    )


def _call_gemini_grounded_brief(peer: PeerCompanyRow, api_key: str) -> dict[str, str] | None:
    """Optional free-tier Gemini 2.0 Flash enrichment strictly grounded in Gold JSON."""
    facts_context = {
        "ticker": peer.ticker,
        "company_name": peer.company_name,
        "company_name_vi": peer.company_name_vi,
        "market": peer.market,
        "accounting_standard": peer.accounting_standard,
        "latest_fiscal_year": peer.latest_fiscal_year,
        "revenue_usd_billions": round((peer.revenue_usd_m or 0.0) / 1000.0, 2),
        "revenue_vnd_trillions": round((peer.revenue_vnd_bn or 0.0) / 1000.0, 2),
        "revenue_yoy_growth_pct": peer.revenue_yoy_growth_pct,
        "net_margin_pct": peer.net_margin_pct,
        "roe_pct": peer.roe_pct,
        "debt_to_equity": peer.debt_to_equity,
        "fcf_margin_pct": peer.fcf_margin_pct,
        "financial_health_score": peer.financial_health_score,
        "total_restatements": peer.total_restatements,
    }
    prompt = (
        "You are a disciplined financial analyst. Using ONLY the audited JSON facts below, "
        "return a strict JSON object with two keys: `summary_vi` (2 concise Vietnamese sentences) "
        "and `summary_en` (2 concise English sentences). NEVER invent, estimate, or introduce any "
        "number that is not present in the JSON.\n\n"
        f"AUDITED_FACTS:\n{json.dumps(facts_context, ensure_ascii=False)}"
    )
    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                GEMINI_API_URL,
                params={"key": api_key},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.1,
                        "responseMimeType": "application/json",
                    },
                },
            )
            resp.raise_for_status()
            body = resp.json()
        raw_text = body["candidates"][0]["content"]["parts"][0]["text"]
        parsed: dict[str, Any] = json.loads(raw_text)
        vi = str(parsed.get("summary_vi", "")).strip()
        en = str(parsed.get("summary_en", "")).strip()
        if vi and en:
            return {"summary_vi": vi, "summary_en": en}
    except Exception as exc:
        logger.warning("gemini_brief_skipped", ticker=peer.ticker, error=str(exc))
    return None


def generate_company_brief(
    peer: PeerCompanyRow,
    gemini_api_key: str = "",
) -> CompanyBriefRow:
    """Generate a grounded financial brief; verify LLM output with Hallucination Guardrail."""
    base = build_deterministic_brief(peer)
    token = gemini_api_key.strip()
    if not token:
        return base

    llm_out = _call_gemini_grounded_brief(peer, api_key=token)
    if not llm_out:
        return base

    audit_vi = verify_brief_grounding(peer, llm_out["summary_vi"])
    audit_en = verify_brief_grounding(peer, llm_out["summary_en"])
    if audit_vi.passed and audit_en.passed:
        return base.model_copy(
            update={
                "generation_mode": "gemini_verified",
                "guardrail_passed": True,
                "summary_vi": llm_out["summary_vi"],
                "summary_en": llm_out["summary_en"],
            }
        )

    logger.warning(
        "ai_hallucination_blocked",
        ticker=peer.ticker,
        unverified_vi=audit_vi.unverified_numbers,
        unverified_en=audit_en.unverified_numbers,
    )
    return base.model_copy(
        update={
            "generation_mode": "deterministic_fallback",
            "guardrail_passed": False,
        }
    )


def generate_all_briefs(
    peers: list[PeerCompanyRow],
    gemini_api_key: str = "",
) -> dict[str, CompanyBriefRow]:
    """Generate audited briefs across all companies in the peer mart."""
    return {p.ticker: generate_company_brief(p, gemini_api_key=gemini_api_key) for p in peers}
