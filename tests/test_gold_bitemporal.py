"""End-to-end test: Iceberg v2 -> DuckDB -> dbt build -> Restatements -> Schema Contract."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from ingestion.config import Settings
from ingestion.contracts import FxRateRecord, compute_fact_id, validate_and_split_filings
from ingestion.pipeline import build_synthetic_accounting_anomalies
from lakehouse.build_gold import (
    export_serving_artifacts,
    materialize_iceberg_to_duckdb,
    run_dbt_build,
)
from lakehouse.iceberg_store import FinPulseLakehouse
from lakehouse.serving_schema import DashboardPayloadContract


def test_bitemporal_restatement_audit_and_serving_contract(tmp_path: Path) -> None:
    settings = Settings(storage_mode="local", local_warehouse_dir=str(tmp_path / "warehouse"))
    lh = FinPulseLakehouse(settings)
    now_utc = datetime.now(UTC)

    lh.upsert_fx_rate(
        FxRateRecord(
            rate_date=date(2025, 3, 1),
            rate=25_000.0,
            source="test_fx",
            ingested_at_utc=now_utc,
        )
    )

    raw_rows = [
        # AAPL FY2022 initial 10-K (has BOTH Income Statement + Balance Sheet)
        {
            "fact_id": compute_fact_id(
                "sec_edgar",
                "AAPL",
                "ANNUAL",
                date(2022, 9, 24),
                date(2022, 10, 28),
                "ACC-2022-ORIG",
            ),
            "source": "sec_edgar",
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "market": "US",
            "entity_type": "CORPORATE",
            "currency": "USD",
            "accounting_standard": "US_GAAP",
            "fiscal_year": 2022,
            "fiscal_period": "FY",
            "period_type": "ANNUAL",
            "fiscal_period_end": date(2022, 9, 24),
            "filed_date": date(2022, 10, 28),
            "form_type": "10-K",
            "accession_number": "ACC-2022-ORIG",
            "is_restatement_filing": False,
            "revenue": 394_000_000_000.0,
            "cost_of_revenue": 223_000_000_000.0,
            "gross_profit": 171_000_000_000.0,
            "operating_income": 119_000_000_000.0,
            "net_income": 99_800_000_000.0,
            "total_assets": 352_755_000_000.0,
            "total_liabilities": 302_083_000_000.0,
            "stockholders_equity": 50_672_000_000.0,
            "operating_cash_flow": 122_151_000_000.0,
            "capex": 10_708_000_000.0,
            "free_cash_flow": 111_443_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": "test-b1",
        },
        # AAPL FY2022 comparative restated 10-K filed 1 year later (+5.0% revenue restatement,
        # Balance Sheet NULL as in real 3-year comparative 10-K -> must NOT wipe out Assets!)
        {
            "fact_id": compute_fact_id(
                "sec_edgar", "AAPL", "ANNUAL", date(2022, 9, 24), date(2023, 11, 3), "ACC-2023-REST"
            ),
            "source": "sec_edgar",
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "market": "US",
            "entity_type": "CORPORATE",
            "currency": "USD",
            "accounting_standard": "US_GAAP",
            "fiscal_year": 2022,
            "fiscal_period": "FY",
            "period_type": "ANNUAL",
            "fiscal_period_end": date(2022, 9, 24),
            "filed_date": date(2023, 11, 3),
            "form_type": "10-K",
            "accession_number": "ACC-2023-REST",
            "is_restatement_filing": False,
            "revenue": 413_700_000_000.0,  # Exactly +5.00% MATERIAL restatement!
            "net_income": 101_000_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": "test-b1",
        },
        # AAPL FY2023 latest annual
        {
            "fact_id": compute_fact_id(
                "sec_edgar", "AAPL", "ANNUAL", date(2023, 9, 30), date(2023, 11, 3), "ACC-2023-FY23"
            ),
            "source": "sec_edgar",
            "ticker": "AAPL",
            "company_name": "Apple Inc.",
            "market": "US",
            "entity_type": "CORPORATE",
            "currency": "USD",
            "accounting_standard": "US_GAAP",
            "fiscal_year": 2023,
            "fiscal_period": "FY",
            "period_type": "ANNUAL",
            "fiscal_period_end": date(2023, 9, 30),
            "filed_date": date(2023, 11, 3),
            "form_type": "10-K",
            "accession_number": "ACC-2023-FY23",
            "is_restatement_filing": False,
            "revenue": 383_285_000_000.0,
            "cost_of_revenue": 214_137_000_000.0,
            "gross_profit": 169_148_000_000.0,
            "operating_income": 114_301_000_000.0,
            "net_income": 96_995_000_000.0,
            "total_assets": 352_583_000_000.0,
            "total_liabilities": 290_437_000_000.0,
            "stockholders_equity": 62_146_000_000.0,
            "operating_cash_flow": 110_543_000_000.0,
            "capex": 10_959_000_000.0,
            "free_cash_flow": 99_584_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": "test-b1",
        },
        # FPT VN30 Corporate (VND -> normalized to USD at 25,000 VND/USD)
        {
            "fact_id": compute_fact_id(
                "vietcap_vn30",
                "FPT",
                "ANNUAL",
                date(2024, 12, 31),
                date(2025, 3, 20),
                "VN-FPT-2024-FY",
            ),
            "source": "vietcap_vn30",
            "ticker": "FPT",
            "company_name": "FPT Corporation",
            "market": "VN",
            "entity_type": "CORPORATE",
            "currency": "VND",
            "accounting_standard": "VAS",
            "fiscal_year": 2024,
            "fiscal_period": "FY",
            "period_type": "ANNUAL",
            "fiscal_period_end": date(2024, 12, 31),
            "filed_date": date(2025, 3, 20),
            "form_type": "VAS-ANNUAL",
            "accession_number": "VN-FPT-2024-FY",
            "is_restatement_filing": False,
            "revenue": 62_500_000_000_000.0,  # Exactly 2,500.0 USD Millions at 25,000 FX!
            "cost_of_revenue": 37_500_000_000_000.0,
            "gross_profit": 25_000_000_000_000.0,
            "operating_income": 11_000_000_000_000.0,
            "net_income": 9_500_000_000_000.0,
            "total_assets": 72_000_000_000_000.0,
            "total_liabilities": 36_000_000_000_000.0,
            "stockholders_equity": 36_000_000_000_000.0,
            "operating_cash_flow": 12_000_000_000_000.0,
            "capex": 3_000_000_000_000.0,
            "free_cash_flow": 9_000_000_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": "test-b1",
        },
        # VCB VN30 Bank
        {
            "fact_id": compute_fact_id(
                "vietcap_vn30",
                "VCB",
                "ANNUAL",
                date(2024, 12, 31),
                date(2025, 3, 25),
                "VN-VCB-2024-FY",
            ),
            "source": "vietcap_vn30",
            "ticker": "VCB",
            "company_name": "Vietcombank",
            "market": "VN",
            "entity_type": "BANK",
            "currency": "VND",
            "accounting_standard": "VAS",
            "fiscal_year": 2024,
            "fiscal_period": "FY",
            "period_type": "ANNUAL",
            "fiscal_period_end": date(2024, 12, 31),
            "filed_date": date(2025, 3, 25),
            "form_type": "VAS-ANNUAL",
            "accession_number": "VN-VCB-2024-FY",
            "is_restatement_filing": False,
            "revenue": 68_500_000_000_000.0,
            "operating_income": 45_000_000_000_000.0,
            "net_income": 33_800_000_000_000.0,
            "total_assets": 2_000_000_000_000_000.0,
            "total_liabilities": 1_804_000_000_000_000.0,
            "stockholders_equity": 196_000_000_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": "test-b1",
        },
        *build_synthetic_accounting_anomalies("test-b1"),
    ]

    valid, quarantined = validate_and_split_filings(raw_rows, batch_id="test-b1")
    assert len(valid) == 5
    assert len(quarantined) == 2

    lh.append_silver_idempotent(valid)
    lh.append_quarantine(quarantined)

    duckdb_path = tmp_path / "warehouse" / "test_finpulse.duckdb"
    materialize_iceberg_to_duckdb(settings, duckdb_path)
    run_dbt_build(duckdb_path)

    serving_dir = tmp_path / "serving"
    payload_path = export_serving_artifacts(duckdb_path, output_dir=serving_dir)
    assert payload_path.exists()
    for mart in (
        "dim_company",
        "fct_financial_statements",
        "mart_restatement_audit",
        "mart_financial_ratios",
        "mart_peer_comparison",
        "mart_accounting_dq_sla",
    ):
        assert (serving_dir / f"{mart}.parquet").exists()

    # Validate strict Producer-Consumer Schema Contract!
    payload = DashboardPayloadContract.model_validate_json(payload_path.read_text(encoding="utf-8"))
    assert payload.meta.total_companies == 3
    assert payload.meta.total_quarantined_filings == 2
    assert payload.meta.total_restatements_detected >= 2  # revenue (+5%) & net_income (+1.2%)

    # Verify exact Bitemporal Restatement Audit math for AAPL FY2022 Revenue
    rev_audit = next(
        r for r in payload.restatements if r.ticker == "AAPL" and r.metric_name == "revenue"
    )
    assert rev_audit.as_reported_value == 394_000_000_000.0
    assert rev_audit.as_restated_value == 413_700_000_000.0
    assert rev_audit.delta_pct == 5.0
    assert rev_audit.severity == "MATERIAL"
    assert rev_audit.initial_accession_number == "ACC-2022-ORIG"
    assert rev_audit.restated_accession_number == "ACC-2023-REST"

    # Verify per-metric arg_max preserved AAPL FY2022 Balance Sheet (debt_to_equity != None)
    aapl_2022 = next(p for p in payload.annual_series_by_ticker["AAPL"] if p.fiscal_year == 2022)
    assert aapl_2022.revenue_usd_m == 413_700.0
    assert aapl_2022.debt_to_equity is not None

    # Verify cross-market FX normalization on FPT (62,500B VND / 25,000 = 2,500 USD Millions)
    fpt_peer = next(p for p in payload.peer_comparison if p.ticker == "FPT")
    assert fpt_peer.revenue_usd_m == 2500.0
    assert fpt_peer.gross_margin_pct == 40.0
    assert fpt_peer.financial_health_score >= 70
