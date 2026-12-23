"""FinPulse Context Sprint 1 Ingestion Pipeline: Live US + VN30 -> Contracts -> Iceberg v2."""

from __future__ import annotations

import argparse
import uuid
from datetime import UTC, date, datetime
from typing import Any

import structlog
from rich.console import Console
from rich.table import Table

from ingestion.collectors.fx import collect_usd_vnd_rate
from ingestion.collectors.sec_edgar import collect_sec_company
from ingestion.collectors.vietcap import collect_vietcap_company
from ingestion.config import COMPANY_BY_TICKER, MONITORED_COMPANIES, Settings, get_settings
from ingestion.contracts import BronzeFilingRecord, compute_fact_id, validate_and_split_filings
from lakehouse.iceberg_store import FinPulseLakehouse

logger = structlog.get_logger(__name__)
console = Console()


def build_synthetic_accounting_anomalies(batch_id: str) -> list[dict[str, Any]]:
    """Generate realistic accounting contract violations to demonstrate DLQ observability."""
    now_utc = datetime.now(UTC)
    return [
        {
            "fact_id": compute_fact_id(
                "sec_edgar", "AAPL", "ANNUAL", date(2024, 9, 28), date(2024, 11, 1), "DLQ-BS-001"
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
            "accession_number": "DLQ-BS-001",
            "is_restatement_filing": False,
            "revenue": 391_000_000_000.0,
            "total_assets": 365_000_000_000.0,
            "total_liabilities": 200_000_000_000.0,
            "stockholders_equity": 50_000_000_000.0,  # Imbalanced by 31.5% -> Quarantine!
            "ingested_at_utc": now_utc,
            "batch_id": batch_id,
        },
        {
            "fact_id": compute_fact_id(
                "vietcap_vn30",
                "FPT",
                "ANNUAL",
                date(2024, 12, 31),
                date(2024, 6, 1),
                "DLQ-TIME-002",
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
            "filed_date": date(2024, 6, 1),  # Filed 6 months BEFORE period end -> Quarantine!
            "form_type": "VAS-ANNUAL",
            "accession_number": "DLQ-TIME-002",
            "is_restatement_filing": False,
            "revenue": 62_849_000_000_000.0,
            "ingested_at_utc": now_utc,
            "batch_id": batch_id,
        },
    ]


def run_ingestion(
    settings: Settings | None = None,
    tickers: list[str] | None = None,
    inject_anomalies: bool = False,
) -> dict[str, Any]:
    """Run full multi-market financial ingestion into Apache Iceberg v2."""
    cfg = settings or get_settings()
    batch_id = f"batch-{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
    lakehouse = FinPulseLakehouse(cfg)

    selected = (
        [COMPANY_BY_TICKER[t.upper()] for t in tickers if t.upper() in COMPANY_BY_TICKER]
        if tickers
        else list(MONITORED_COMPANIES)
    )

    fx_rate = collect_usd_vnd_rate()
    lakehouse.upsert_fx_rate(fx_rate)

    all_bronze: list[BronzeFilingRecord] = []
    all_raw_facts: list[dict[str, Any]] = []

    for company in selected:
        if company.market == "US":
            bronze, raw = collect_sec_company(
                company, batch_id=batch_id, user_agent=cfg.sec_user_agent
            )
        else:
            bronze, raw = collect_vietcap_company(company, batch_id=batch_id)
        all_bronze.extend(bronze)
        all_raw_facts.extend(raw)

    if inject_anomalies:
        all_raw_facts.extend(build_synthetic_accounting_anomalies(batch_id))

    valid_facts, quarantined_facts = validate_and_split_filings(all_raw_facts, batch_id=batch_id)

    bronze_written = lakehouse.append_bronze(all_bronze)
    silver_written = lakehouse.append_silver_idempotent(valid_facts)
    quarantine_written = lakehouse.append_quarantine(quarantined_facts)
    counts = lakehouse.table_counts()

    summary = {
        "batch_id": batch_id,
        "companies_processed": len(selected),
        "fx_usd_vnd": fx_rate.rate,
        "raw_extracted": len(all_raw_facts),
        "valid_facts": len(valid_facts),
        "quarantined_facts": len(quarantined_facts),
        "bronze_written": bronze_written,
        "silver_written": silver_written,
        "quarantine_written": quarantine_written,
        "lakehouse_counts": counts,
    }
    logger.info(
        "finpulse_ingestion_complete",
        **{k: v for k, v in summary.items() if k != "lakehouse_counts"},
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="FinPulse Context Multi-Market Ingestion CLI")
    parser.add_argument(
        "--tickers",
        type=str,
        default="",
        help="Optional comma-separated tickers (e.g. AAPL,MSFT,FPT,VCB). Defaults to all 20.",
    )
    parser.add_argument(
        "--inject-anomalies",
        action="store_true",
        help="Inject 2 synthetic accounting contract violations to populate Quarantine DLQ.",
    )
    args = parser.parse_args()
    ticker_list = [t.strip().upper() for t in args.tickers.split(",") if t.strip()] or None

    res = run_ingestion(tickers=ticker_list, inject_anomalies=args.inject_anomalies)

    tbl = Table(title=f"FinPulse Context — Ingestion Summary ({res['batch_id']})")
    tbl.add_column("Metric", style="cyan")
    tbl.add_column("Value", justify="right", style="bold")
    tbl.add_row("Companies Processed", str(res["companies_processed"]))
    tbl.add_row("Live FX (USD/VND)", f"{res['fx_usd_vnd']:,.2f}")
    tbl.add_row("Raw Bitemporal Filings Extracted", str(res["raw_extracted"]))
    tbl.add_row("Passed Accounting Contracts", str(res["valid_facts"]))
    tbl.add_row("Routed to Quarantine (DLQ)", str(res["quarantined_facts"]))
    tbl.add_row("New Silver Facts Appended", str(res["silver_written"]))
    tbl.add_row("Total Silver Rows in Iceberg", str(res["lakehouse_counts"]["silver"]["rows"]))
    tbl.add_row(
        "Total Quarantine Rows in Iceberg", str(res["lakehouse_counts"]["quarantine"]["rows"])
    )
    console.print(tbl)


if __name__ == "__main__":
    main()
