"""Unit tests for Pydantic Accounting Data Contracts & Quarantine DLQ splitter."""

from __future__ import annotations

from datetime import UTC, date, datetime

from ingestion.contracts import (
    compute_fact_id,
    validate_and_split_filings,
)


def _base_corporate_row(**overrides: object) -> dict[str, object]:
    now_utc = datetime.now(UTC)
    row: dict[str, object] = {
        "fact_id": compute_fact_id(
            "sec_edgar",
            "AAPL",
            "ANNUAL",
            date(2024, 9, 28),
            date(2024, 11, 1),
            "0000320193-24-000123",
        ),
        "source": "sec_edgar",
        "ticker": "AAPL",
        "company_name": "Apple Inc.",
        "market": "US",
        "entity_type": "CORPORATE",
        "currency": "USD",
        "accounting_standard": "US_GAAP",
        "fiscal_year": 2024,
        "fiscal_period": "FY",
        "period_type": "ANNUAL",
        "fiscal_period_end": date(2024, 9, 28),
        "filed_date": date(2024, 11, 1),
        "form_type": "10-K",
        "accession_number": "0000320193-24-000123",
        "is_restatement_filing": False,
        "revenue": 391_035_000_000.0,
        "cost_of_revenue": 210_352_000_000.0,
        "gross_profit": 180_683_000_000.0,
        "operating_income": 123_216_000_000.0,
        "net_income": 93_736_000_000.0,
        "eps": 6.08,
        "total_assets": 364_980_000_000.0,
        "total_liabilities": 308_030_000_000.0,
        "stockholders_equity": 56_950_000_000.0,
        "operating_cash_flow": 118_254_000_000.0,
        "capex": 9_447_000_000.0,
        "free_cash_flow": 108_807_000_000.0,
        "ingested_at_utc": now_utc,
        "batch_id": "test-batch",
    }
    row.update(overrides)
    return row


def test_valid_corporate_filing_passes_accounting_equations() -> None:
    valid, quarantined = validate_and_split_filings([_base_corporate_row()], batch_id="test-batch")
    assert len(valid) == 1
    assert len(quarantined) == 0
    assert valid[0].balance_sheet_diff_pct == 0.0


def test_balance_sheet_imbalance_routes_to_quarantine() -> None:
    bad = _base_corporate_row(stockholders_equity=10_000_000_000.0)
    valid, quarantined = validate_and_split_filings([bad], batch_id="test-batch")
    assert len(valid) == 0
    assert len(quarantined) == 1
    assert "Balance Sheet equation failed" in quarantined[0].failure_reason


def test_gross_profit_mismatch_routes_to_quarantine() -> None:
    bad = _base_corporate_row(gross_profit=90_000_000_000.0)
    valid, quarantined = validate_and_split_filings([bad], batch_id="test-batch")
    assert len(valid) == 0
    assert len(quarantined) == 1
    assert "Gross Profit identity failed" in quarantined[0].failure_reason


def test_temporal_violation_routes_to_quarantine() -> None:
    bad = _base_corporate_row(
        fiscal_period_end=date(2024, 12, 31),
        filed_date=date(2024, 6, 15),
    )
    valid, quarantined = validate_and_split_filings([bad], batch_id="test-batch")
    assert len(valid) == 0
    assert len(quarantined) == 1
    assert "Temporal violation" in quarantined[0].failure_reason


def test_negative_corporate_revenue_and_empty_row_quarantined() -> None:
    neg_rev = _base_corporate_row(revenue=-500.0, cost_of_revenue=None, gross_profit=None)
    empty = _base_corporate_row(
        revenue=None,
        cost_of_revenue=None,
        gross_profit=None,
        net_income=None,
        total_assets=None,
        total_liabilities=None,
        stockholders_equity=None,
    )
    valid, quarantined = validate_and_split_filings([neg_rev, empty], batch_id="test-batch")
    assert len(valid) == 0
    assert len(quarantined) == 2


def test_bank_filing_validates_balance_sheet_without_gross_profit() -> None:
    bank = _base_corporate_row(
        ticker="VCB",
        company_name="Vietcombank",
        market="VN",
        entity_type="BANK",
        currency="VND",
        accounting_standard="VAS",
        source="vietcap_vn30",
        cost_of_revenue=None,
        gross_profit=None,
        total_assets=2_000_000_000_000_000.0,
        total_liabilities=1_810_000_000_000_000.0,
        stockholders_equity=190_000_000_000_000.0,
    )
    valid, quarantined = validate_and_split_filings([bank], batch_id="test-batch")
    assert len(valid) == 1
    assert len(quarantined) == 0


def test_bitemporal_fact_id_distinguishes_restatements() -> None:
    id_initial = compute_fact_id(
        "sec_edgar", "AAPL", "ANNUAL", date(2022, 9, 24), date(2022, 10, 28), "0000320193-22-000108"
    )
    id_restated = compute_fact_id(
        "sec_edgar", "AAPL", "ANNUAL", date(2022, 9, 24), date(2023, 11, 3), "0000320193-23-000106"
    )
    assert id_initial != id_restated
