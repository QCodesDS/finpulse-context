"""Unit & integration tests for Hallucination Guardrail, AI Briefs, MCP Server & Lambda."""

from __future__ import annotations

import json
from typing import Any

from ai_context.briefs import build_deterministic_brief, generate_company_brief
from ai_context.guardrail import verify_brief_grounding
from ai_context.lambda_handler import lambda_handler
from ai_context.mcp_server import FinPulseContextService, handle_jsonrpc_message
from lakehouse.serving_schema import (
    AccountingDqSlaRow,
    DashboardPayloadContract,
    IcebergSnapshotSummary,
    PayloadMeta,
    PeerCompanyRow,
    PeriodRatioPoint,
    RestatementAuditRow,
)


def _sample_peer(ticker: str = "FPT", market: str = "VN") -> PeerCompanyRow:
    is_us = market == "US"
    return PeerCompanyRow(
        ticker=ticker,
        company_name="Microsoft Corporation" if is_us else "FPT Corporation",
        company_name_vi="Microsoft Corp." if is_us else "Tập đoàn FPT",
        market="US" if is_us else "VN",
        exchange="NASDAQ" if is_us else "HOSE",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="USD" if is_us else "VND",
        accounting_standard="US_GAAP" if is_us else "VAS",
        accounting_quality_tier="EXCELLENT",
        latest_fiscal_year=2024,
        latest_period_end="2024-12-31",
        latest_filed_date="2025-03-20",
        latest_accession_number="0000789019-24-000010" if is_us else "VN-FPT-2024-FY",
        revenue=245_122_000_000.0 if is_us else 62_849_000_000_000.0,
        net_income=88_136_000_000.0 if is_us else 9_427_000_000_000.0,
        revenue_usd_m=245_122.0 if is_us else 2_410.6,
        net_income_usd_m=88_136.0 if is_us else 361.6,
        total_assets_usd_m=512_163.0 if is_us else 2_761.5,
        free_cash_flow_usd_m=74_071.0 if is_us else 318.3,
        revenue_vnd_bn=6_390_790.0 if is_us else 62_849.0,
        net_income_vnd_bn=2_297_870.0 if is_us else 9_427.0,
        revenue_yoy_growth_pct=15.7 if is_us else 19.4,
        net_income_yoy_growth_pct=21.8 if is_us else 20.9,
        gross_margin_pct=69.8 if is_us else 37.7,
        operating_margin_pct=44.6 if is_us else 17.6,
        net_margin_pct=36.0 if is_us else 15.0,
        roe_pct=32.8 if is_us else 26.3,
        roa_pct=17.2 if is_us else 13.1,
        debt_to_equity=0.91 if is_us else 1.01,
        fcf_margin_pct=30.2 if is_us else 13.2,
        financial_health_score=95 if is_us else 88,
        health_grade="STRONG",
        total_restatements=2 if is_us else 0,
        material_restatements=1 if is_us else 0,
        last_restatement_date="2024-07-30" if is_us else None,
        market_health_rank=1,
    )


def _sample_contract() -> DashboardPayloadContract:
    fpt = _sample_peer("FPT", "VN")
    msft = _sample_peer("MSFT", "US")
    return DashboardPayloadContract(
        meta=PayloadMeta(
            generated_at_utc="2025-03-21T00:00:00+00:00",
            fx_usd_vnd=26071.88,
            total_companies=2,
            us_companies=1,
            vn_companies=1,
            total_silver_filings=196,
            total_quarantined_filings=2,
            overall_contract_pass_rate_pct=98.99,
            total_restatements_detected=1,
            material_restatements_detected=1,
            scd_type2_versions=2,
            iceberg_snapshots=[
                IcebergSnapshotSummary(
                    table_name="finpulse.silver_financial_facts",
                    snapshot_id="12345",
                    row_count=196,
                    exported_at_utc="2025-03-21T00:00:00+00:00",
                )
            ],
        ),
        peer_comparison=[msft, fpt],
        annual_series_by_ticker={
            "FPT": [
                PeriodRatioPoint(
                    fiscal_year=2024,
                    fiscal_period="FY",
                    fiscal_period_end="2024-12-31",
                    latest_filed_date="2025-03-20",
                    latest_accession_number="VN-FPT-2024-FY",
                    filing_versions_count=1,
                    revenue_usd_m=2410.6,
                    net_income_usd_m=361.6,
                    revenue_vnd_bn=62849.0,
                    net_income_vnd_bn=9427.0,
                    revenue_yoy_growth_pct=19.4,
                    gross_margin_pct=37.7,
                    net_margin_pct=15.0,
                    roe_pct=26.3,
                    debt_to_equity=1.01,
                    fcf_margin_pct=13.2,
                    financial_health_score=88,
                    health_grade="STRONG",
                )
            ],
            "MSFT": [],
        },
        quarterly_series_by_ticker={"FPT": [], "MSFT": []},
        restatements=[
            RestatementAuditRow(
                audit_id="MSFT|ANNUAL|2022-06-30|revenue",
                ticker="MSFT",
                company_name="Microsoft Corporation",
                market="US",
                currency="USD",
                period_type="ANNUAL",
                fiscal_year=2022,
                fiscal_period="FY",
                fiscal_period_end="2022-06-30",
                metric_name="revenue",
                initial_filed_date="2022-07-28",
                initial_form_type="10-K",
                initial_accession_number="0001564590-22-026876",
                as_reported_value=198_270_000_000.0,
                restated_filed_date="2023-07-27",
                restated_form_type="10-K",
                restated_accession_number="0000950170-23-035122",
                as_restated_value=208_500_000_000.0,
                delta_value=10_230_000_000.0,
                delta_pct=5.16,
                days_to_restatement=364,
                severity="MATERIAL",
            )
        ],
        dq_sla=[
            AccountingDqSlaRow(
                ticker="FPT",
                company_name="FPT Corporation",
                market="VN",
                accounting_standard="VAS",
                clean_filings=20,
                quarantined_filings=0,
                contract_pass_rate_pct=100.0,
                avg_bs_diff_pct=0.0,
                max_bs_diff_pct=0.0,
                latest_filed_date="2025-03-20",
                quality_tier="EXCELLENT",
                sla_status="HEALTHY",
            )
        ],
        quarantine_samples=[],
        briefs_by_ticker={"FPT": build_deterministic_brief(fpt)},
    )


def test_guardrail_passes_audited_deterministic_brief() -> None:
    fpt = _sample_peer("FPT", "VN")
    brief = build_deterministic_brief(fpt)
    assert verify_brief_grounding(fpt, brief.summary_vi).passed is True
    assert verify_brief_grounding(fpt, brief.summary_en).passed is True


def test_guardrail_blocks_hallucinated_financial_numbers(monkeypatch: Any) -> None:
    fpt = _sample_peer("FPT", "VN")
    # Simulate an LLM hallucinating 48.9% ROE and 99.5B revenue!
    hallucinated = "FPT achieved 48.9% ROE and $99.5B revenue in FY2024."
    audit = verify_brief_grounding(fpt, hallucinated)
    assert audit.passed is False
    assert "48.9" in audit.unverified_numbers
    assert "99.5" in audit.unverified_numbers

    # End-to-end fallback test: monkeypatch Gemini call to return hallucinated numbers
    monkeypatch.setattr(
        "ai_context.briefs._call_gemini_grounded_brief",
        lambda _peer, api_key: {
            "summary_vi": "FPT đạt ROE 48.9% trong năm 2024.",
            "summary_en": hallucinated,
        },
    )
    safe_brief = generate_company_brief(fpt, gemini_api_key="dummy-key-for-test")
    assert safe_brief.generation_mode == "deterministic_fallback"
    assert safe_brief.guardrail_passed is False
    assert "48.9" not in safe_brief.summary_vi
    assert "26.3%" in safe_brief.summary_vi


def test_mcp_jsonrpc_protocol_and_all_four_tools() -> None:
    svc = FinPulseContextService(_sample_contract())

    init_resp = handle_jsonrpc_message(svc, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
    assert init_resp is not None
    assert init_resp["result"]["serverInfo"]["name"] == "finpulse-context-mcp"

    list_resp = handle_jsonrpc_message(svc, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert list_resp is not None
    tool_names = [t["name"] for t in list_resp["result"]["tools"]]
    assert set(tool_names) == {
        "get_company_financials",
        "compare_peers",
        "audit_restatements",
        "screen_financial_health",
    }

    # Tool 1: get_company_financials
    r1 = handle_jsonrpc_message(
        svc,
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "get_company_financials", "arguments": {"ticker": "FPT"}},
        },
    )
    assert r1 is not None and r1["result"]["isError"] is False
    d1 = json.loads(r1["result"]["content"][0]["text"])
    assert d1["ticker"] == "FPT"
    assert d1["citation"]["accession_number"] == "VN-FPT-2024-FY"

    # Tool 2: compare_peers (cross-market FPT vs MSFT)
    d2 = svc.dispatch_tool("compare_peers", {"tickers": ["FPT", "MSFT"]})
    assert d2["compared_count"] == 2
    assert {p["market"] for p in d2["peers"]} == {"US", "VN"}

    # Tool 3: audit_restatements
    d3 = svc.dispatch_tool("audit_restatements", {"ticker": "MSFT", "severity": "MATERIAL"})
    assert d3["total_matching_restatements"] == 1
    assert d3["restatements"][0]["delta_pct"] == 5.16

    # Tool 4: screen_financial_health
    d4 = svc.dispatch_tool("screen_financial_health", {"market": "VN", "min_health_score": 80})
    assert d4["matched_count"] == 1
    assert d4["companies"][0]["ticker"] == "FPT"


def test_lambda_handler_health_and_tools_routes() -> None:
    health = lambda_handler({"httpMethod": "GET", "path": "/health"})
    assert health["statusCode"] == 200
    assert json.loads(health["body"])["status"] == "ok"

    tools = lambda_handler({"httpMethod": "GET", "path": "/tools"})
    assert tools["statusCode"] == 200
    assert len(json.loads(tools["body"])["tools"]) == 4
