"""Numerical Hallucination Guardrail for Grounded Financial AI Briefs.

Extracts quantitative figures from candidate LLM-generated financial commentary and verifies
every number against the company's audited dbt Gold ground truth before allowing publication.
If any ungrounded/fabricated figure is detected, callers reject the LLM output and fall back
to a 100% deterministic, audited brief.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from lakehouse.serving_schema import PeerCompanyRow

# Matches full standalone numeric literals (either comma-grouped or plain) without slicing digits
_NUMBER_RE = re.compile(
    r"(?<![A-Za-z0-9_])([+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?|[+-]?\d+(?:\.\d+)?)(?![0-9])"
)

# Structural / non-metric numbers commonly used in prose (e.g. "0-100", "10-K", "30", "0", "1")
_BENIGN_STRUCTURAL_NUMBERS: frozenset[float] = frozenset(
    {0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 10.0, 100.0}
)


@dataclass(frozen=True)
class HallucinationAuditResult:
    passed: bool
    verified_numbers: list[str]
    unverified_numbers: list[str]


def _collect_ground_truth_numbers(peer: PeerCompanyRow) -> list[float]:
    """Build the exhaustive set of audited numerical representations for a company."""
    truth: list[float] = [
        float(peer.latest_fiscal_year),
        float(peer.financial_health_score),
        float(peer.total_restatements),
        float(peer.material_restatements),
        float(peer.market_health_rank),
    ]

    # Add raw ratio & normalized figures plus human display scales (USD Billions / VND Trillions)
    direct_fields: tuple[float | None, ...] = (
        peer.revenue_usd_m,
        peer.net_income_usd_m,
        peer.total_assets_usd_m,
        peer.free_cash_flow_usd_m,
        peer.revenue_vnd_bn,
        peer.net_income_vnd_bn,
        peer.revenue_yoy_growth_pct,
        peer.net_income_yoy_growth_pct,
        peer.gross_margin_pct,
        peer.operating_margin_pct,
        peer.net_margin_pct,
        peer.roe_pct,
        peer.roa_pct,
        peer.debt_to_equity,
        peer.fcf_margin_pct,
    )
    for val in direct_fields:
        if val is not None:
            truth.append(float(val))
            truth.append(abs(float(val)))

    # Common display scaling: USD Millions -> Billions (/1000), VND Billions -> Trillions (/1000)
    scale_fields: tuple[float | None, ...] = (
        peer.revenue_usd_m,
        peer.net_income_usd_m,
        peer.total_assets_usd_m,
        peer.free_cash_flow_usd_m,
        peer.revenue_vnd_bn,
        peer.net_income_vnd_bn,
    )
    for val in scale_fields:
        if val is not None:
            scaled = float(val) / 1000.0
            truth.append(scaled)
            truth.append(abs(scaled))

    # Extract date components from latest_filed_date & latest_period_end (YYYY, MM, DD)
    for dt_str in (peer.latest_filed_date, peer.latest_period_end):
        for part in dt_str.split("-"):
            if part.isdigit():
                truth.append(float(int(part)))

    return truth


def _matches_truth(candidate: float, truth_values: list[float]) -> bool:
    if abs(candidate) in _BENIGN_STRUCTURAL_NUMBERS:
        return True
    for ref in truth_values:
        # Allow clean display rounding (e.g., 391.035B -> 391.0B or 26.84% -> 26.8%)
        abs_tol = 0.55 if abs(ref) >= 10.0 else 0.15
        rel_tol = abs(ref) * 0.015
        if abs(candidate - ref) <= max(abs_tol, rel_tol):
            return True
    return False


def verify_brief_grounding(peer: PeerCompanyRow, candidate_text: str) -> HallucinationAuditResult:
    """Verify every numerical figure in `candidate_text` matches audited Gold truth."""
    truth = _collect_ground_truth_numbers(peer)
    verified: list[str] = []
    unverified: list[str] = []

    # Strip accession numbers and form codes like 10-K / 10-Q / VN30 before scanning numbers
    cleaned = re.sub(r"\b\d{10}-\d{2}-\d{6}\b", " ", candidate_text)
    cleaned = re.sub(r"\b(10-K/A|10-Q/A|10-K|10-Q|VN30|Q[1-4])\b", " ", cleaned)

    for match in _NUMBER_RE.finditer(cleaned):
        raw_token = match.group(1)
        try:
            num = float(raw_token.replace(",", ""))
        except ValueError:
            continue
        if _matches_truth(num, truth):
            verified.append(raw_token)
        else:
            unverified.append(raw_token)

    return HallucinationAuditResult(
        passed=len(unverified) == 0,
        verified_numbers=verified,
        unverified_numbers=unverified,
    )
