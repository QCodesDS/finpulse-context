"""Integration tests for Apache Iceberg v2 idempotency, Quarantine DLQ & Bitemporal storage."""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from ingestion.config import Settings
from ingestion.contracts import (
    BronzeFilingRecord,
    FxRateRecord,
    compute_fact_id,
    validate_and_split_filings,
)
from ingestion.pipeline import build_synthetic_accounting_anomalies
from lakehouse.iceberg_store import FinPulseLakehouse


def test_iceberg_idempotent_append_and_bitemporal_versions(tmp_path: Path) -> None:
    settings = Settings(storage_mode="local", local_warehouse_dir=str(tmp_path / "warehouse"))
    lh = FinPulseLakehouse(settings)
    now_utc = datetime.now(UTC)

    raw_initial = {
        "fact_id": compute_fact_id(
            "sec_edgar",
            "MSFT",
            "ANNUAL",
            date(2024, 6, 30),
            date(2024, 7, 30),
            "0000950170-24-087843",
        ),
        "source": "sec_edgar",
        "ticker": "MSFT",
        "company_name": "Microsoft Corporation",
        "market": "US",
        "entity_type": "CORPORATE",
        "currency": "USD",
        "accounting_standard": "US_GAAP",
        "fiscal_year": 2024,
        "fiscal_period": "FY",
        "period_type": "ANNUAL",
        "fiscal_period_end": date(2024, 6, 30),
        "filed_date": date(2024, 7, 30),
        "form_type": "10-K",
        "accession_number": "0000950170-24-087843",
        "is_restatement_filing": False,
        "revenue": 245_122_000_000.0,
        "total_assets": 512_163_000_000.0,
        "total_liabilities": 243_686_000_000.0,
        "stockholders_equity": 268_477_000_000.0,
        "ingested_at_utc": now_utc,
        "batch_id": "b1",
    }

    valid, quarantined = validate_and_split_filings(
        [raw_initial, *build_synthetic_accounting_anomalies("b1")], batch_id="b1"
    )
    assert len(valid) == 1
    assert len(quarantined) == 2

    assert (
        lh.append_bronze(
            [
                BronzeFilingRecord(
                    bronze_id="brz-1",
                    source="sec_edgar",
                    ticker="MSFT",
                    market="US",
                    section="SUMMARY",
                    payload_json='{"ok":true}',
                    ingested_at_utc=now_utc,
                    batch_id="b1",
                )
            ]
        )
        == 1
    )
    assert lh.append_silver_idempotent(valid) == 1
    assert lh.append_quarantine(quarantined) == 2
    assert (
        lh.upsert_fx_rate(
            FxRateRecord(
                rate_date=date(2025, 1, 15),
                rate=25400.0,
                source="open_er_api",
                ingested_at_utc=now_utc,
            )
        )
        == 1
    )

    # Re-running the identical batch must insert 0 duplicates in both Silver and Quarantine!
    assert lh.append_silver_idempotent(valid) == 0
    assert lh.append_quarantine(quarantined) == 0
    assert (
        lh.upsert_fx_rate(
            FxRateRecord(
                rate_date=date(2025, 1, 15),
                rate=25400.0,
                source="open_er_api",
                ingested_at_utc=now_utc,
            )
        )
        == 0
    )

    # Appending a restated 10-K/A for the same period_end must create a 2nd bitemporal row
    raw_restated = {
        **raw_initial,
        "fact_id": compute_fact_id(
            "sec_edgar",
            "MSFT",
            "ANNUAL",
            date(2024, 6, 30),
            date(2025, 7, 29),
            "0000950170-25-099999",
        ),
        "filed_date": date(2025, 7, 29),
        "form_type": "10-K/A",
        "accession_number": "0000950170-25-099999",
        "is_restatement_filing": True,
        "revenue": 245_300_000_000.0,
    }
    valid_r, _ = validate_and_split_filings([raw_restated], batch_id="b2")
    assert lh.append_silver_idempotent(valid_r) == 1

    counts = lh.table_counts()
    assert counts["bronze"]["rows"] == 1
    assert counts["silver"]["rows"] == 2
    assert counts["quarantine"]["rows"] == 2
    assert counts["fx"]["rows"] == 1
