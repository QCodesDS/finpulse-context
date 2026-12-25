"""FinPulse Context Gold Layer Builder (Iceberg v2 -> DuckDB -> dbt Core -> Serving)."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
import structlog
from rich.console import Console
from rich.table import Table

from ai_context.briefs import generate_all_briefs
from ingestion.config import MONITORED_COMPANIES, Settings, get_settings
from ingestion.pipeline import run_ingestion
from lakehouse.iceberg_store import (
    BRONZE_TABLE,
    FX_ARROW_SCHEMA,
    FX_TABLE,
    QUARANTINE_ARROW_SCHEMA,
    QUARANTINE_TABLE,
    SILVER_ARROW_SCHEMA,
    SILVER_TABLE,
    FinPulseLakehouse,
)
from lakehouse.serving_schema import DashboardPayloadContract, PeerCompanyRow

logger = structlog.get_logger(__name__)
console = Console()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DBT_DIR = PROJECT_ROOT / "transform"
DASHBOARD_DATA_DIR = PROJECT_ROOT / "dashboard" / "data"

GOLD_MARTS: tuple[str, ...] = (
    "dim_company",
    "fct_financial_statements",
    "mart_restatement_audit",
    "mart_financial_ratios",
    "mart_peer_comparison",
    "mart_accounting_dq_sla",
)


def _build_company_registry_arrow() -> pa.Table:
    rows = [
        {
            "ticker": c.ticker,
            "company_name": c.company_name,
            "company_name_vi": c.company_name_vi,
            "market": c.market,
            "exchange": c.exchange,
            "sector": c.sector,
            "sector_vi": c.sector_vi,
            "entity_type": c.entity_type,
            "currency": c.currency,
            "accounting_standard": c.accounting_standard,
            "sec_cik": c.sec_cik or "",
        }
        for c in MONITORED_COMPANIES
    ]
    return pa.Table.from_pylist(rows)


def materialize_iceberg_to_duckdb(settings: Settings, duckdb_path: Path) -> dict[str, Any]:
    """Load active Apache Iceberg v2 snapshots into DuckDB `raw_iceberg` schema."""
    lakehouse = FinPulseLakehouse(settings)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(UTC)

    bronze_tbl = lakehouse.bronze_table
    silver_tbl = lakehouse.silver_table
    quarantine_tbl = lakehouse.quarantine_table
    fx_tbl = lakehouse.fx_table

    bronze_snap = bronze_tbl.current_snapshot()
    silver_snap = silver_tbl.current_snapshot()
    quar_snap = quarantine_tbl.current_snapshot()
    fx_snap = fx_tbl.current_snapshot()

    silver_arrow = (
        silver_tbl.scan().to_arrow()
        if silver_snap is not None
        else pa.Table.from_pylist([], schema=SILVER_ARROW_SCHEMA)
    )
    quarantine_arrow = (
        quarantine_tbl.scan().to_arrow()
        if quar_snap is not None
        else pa.Table.from_pylist([], schema=QUARANTINE_ARROW_SCHEMA)
    )
    fx_arrow = (
        fx_tbl.scan().to_arrow()
        if fx_snap is not None
        else pa.Table.from_pylist([], schema=FX_ARROW_SCHEMA)
    )
    registry_arrow = _build_company_registry_arrow()

    snap_meta_rows = [
        {
            "table_name": BRONZE_TABLE,
            "snapshot_id": str(bronze_snap.snapshot_id) if bronze_snap is not None else "none",
            "row_count": bronze_tbl.scan().to_arrow().num_rows if bronze_snap is not None else 0,
            "exported_at_utc": now_utc,
        },
        {
            "table_name": SILVER_TABLE,
            "snapshot_id": str(silver_snap.snapshot_id) if silver_snap is not None else "none",
            "row_count": silver_arrow.num_rows,
            "exported_at_utc": now_utc,
        },
        {
            "table_name": QUARANTINE_TABLE,
            "snapshot_id": str(quar_snap.snapshot_id) if quar_snap is not None else "none",
            "row_count": quarantine_arrow.num_rows,
            "exported_at_utc": now_utc,
        },
        {
            "table_name": FX_TABLE,
            "snapshot_id": str(fx_snap.snapshot_id) if fx_snap is not None else "none",
            "row_count": fx_arrow.num_rows,
            "exported_at_utc": now_utc,
        },
    ]
    snap_meta_arrow = pa.Table.from_pylist(snap_meta_rows)

    with duckdb.connect(str(duckdb_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw_iceberg")
        con.register("silver_arrow", silver_arrow)
        con.register("quarantine_arrow", quarantine_arrow)
        con.register("fx_arrow", fx_arrow)
        con.register("registry_arrow", registry_arrow)
        con.register("snap_meta_arrow", snap_meta_arrow)

        con.execute(
            "CREATE OR REPLACE TABLE raw_iceberg.silver_financial_facts "
            "AS SELECT * FROM silver_arrow"
        )
        con.execute(
            "CREATE OR REPLACE TABLE raw_iceberg.quarantine_accounting_errors "
            "AS SELECT * FROM quarantine_arrow"
        )
        con.execute("CREATE OR REPLACE TABLE raw_iceberg.fx_rates_daily AS SELECT * FROM fx_arrow")
        con.execute(
            "CREATE OR REPLACE TABLE raw_iceberg.company_registry AS SELECT * FROM registry_arrow"
        )
        con.execute(
            "CREATE OR REPLACE TABLE raw_iceberg.iceberg_snapshot_metadata "
            "AS SELECT * FROM snap_meta_arrow"
        )

    logger.info(
        "iceberg_materialized_to_duckdb",
        silver_rows=silver_arrow.num_rows,
        quarantine_rows=quarantine_arrow.num_rows,
        fx_rows=fx_arrow.num_rows,
    )
    return {
        "silver_rows": silver_arrow.num_rows,
        "quarantine_rows": quarantine_arrow.num_rows,
    }


def run_dbt_build(duckdb_path: Path) -> None:
    """Execute `dbt build` (staging -> SCD2 snapshot -> 6 Gold Marts -> all schema tests)."""
    dbt_bin = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    cmd = [
        str(dbt_bin),
        "build",
        "--no-send-anonymous-usage-stats",
        "--project-dir",
        str(DBT_DIR),
        "--profiles-dir",
        str(DBT_DIR),
    ]
    env = os.environ.copy()
    env["FINPULSE_DUCKDB_PATH"] = str(duckdb_path.resolve())
    env["PYTHONIOENCODING"] = "utf-8"

    result = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8")
    if result.stdout:
        console.print(result.stdout.strip())
    if result.returncode != 0:
        if result.stderr:
            console.print(f"[red]{result.stderr.strip()}[/red]")
        raise RuntimeError(f"dbt build failed with exit code {result.returncode}")


def _serialize(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.astimezone(UTC).isoformat() if val.tzinfo else val.strftime("%Y-%m-%dT%H:%M:%S")
    if isinstance(val, date):
        return val.isoformat()
    return val


def _fetch_dicts(con: duckdb.DuckDBPyConnection, query: str) -> list[dict[str, Any]]:
    cur = con.execute(query)
    cols = [d[0] for d in cur.description] if cur.description else []
    return [{c: _serialize(v) for c, v in zip(cols, row, strict=True)} for row in cur.fetchall()]


def export_serving_artifacts(
    duckdb_path: Path,
    output_dir: Path = DASHBOARD_DATA_DIR,
    gemini_api_key: str = "",
) -> Path:
    """Export all 6 Gold Marts as Parquet + Producer-Consumer Contract-validated JSON payload."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_at_utc = datetime.now(UTC).isoformat()

    with duckdb.connect(str(duckdb_path), read_only=True) as con:
        for mart in GOLD_MARTS:
            parquet_path = (output_dir / f"{mart}.parquet").as_posix()
            con.execute(f"COPY main_gold.{mart} TO '{parquet_path}' (FORMAT PARQUET)")

        peer_rows = _fetch_dicts(con, "SELECT * FROM main_gold.mart_peer_comparison")
        dq_rows = _fetch_dicts(con, "SELECT * FROM main_gold.mart_accounting_dq_sla")
        restatement_rows = _fetch_dicts(
            con,
            "SELECT * FROM main_gold.mart_restatement_audit LIMIT 120",
        )
        quarantine_samples = _fetch_dicts(
            con,
            """
            SELECT ticker, source, fiscal_period_end, filed_date, failure_reason
            FROM main_staging.stg_quarantine_errors
            ORDER BY quarantined_at_utc DESC, ticker, fiscal_period_end DESC
            LIMIT 40
            """,
        )
        snapshots = _fetch_dicts(
            con,
            "SELECT * FROM raw_iceberg.iceberg_snapshot_metadata ORDER BY table_name",
        )

        ratio_cols = """
            ticker, period_type, fiscal_year, fiscal_period, fiscal_period_end,
            latest_filed_date, latest_accession_number, filing_versions_count,
            revenue_usd_m, net_income_usd_m, free_cash_flow_usd_m,
            revenue_vnd_bn, net_income_vnd_bn,
            revenue_yoy_growth_pct, gross_margin_pct, net_margin_pct,
            roe_pct, debt_to_equity, fcf_margin_pct,
            financial_health_score, health_grade
        """
        all_ratios = _fetch_dicts(
            con,
            f"""
            SELECT {ratio_cols}
            FROM main_gold.mart_financial_ratios
            ORDER BY ticker, period_type, fiscal_period_end ASC
            """,
        )

        fx_row = con.execute(
            "SELECT COALESCE("
            "(SELECT rate FROM raw_iceberg.fx_rates_daily ORDER BY rate_date DESC LIMIT 1), "
            "25450.0)"
        ).fetchone()
        fx_rate = float(fx_row[0]) if fx_row else 25450.0

        scd_row = con.execute("SELECT COUNT(*) FROM snapshots.snap_dim_company").fetchone()
        scd_versions = int(scd_row[0]) if scd_row else 0

        tot_silver_row = con.execute(
            "SELECT COUNT(*) FROM main_staging.stg_financial_facts"
        ).fetchone()
        tot_quar_row = con.execute(
            "SELECT COUNT(*) FROM main_staging.stg_quarantine_errors"
        ).fetchone()
        tot_rest_row = con.execute(
            "SELECT COUNT(*) FROM main_gold.mart_restatement_audit"
        ).fetchone()
        mat_rest_row = con.execute(
            "SELECT COUNT(*) FROM main_gold.mart_restatement_audit WHERE severity = 'MATERIAL'"
        ).fetchone()

    annual_by_ticker: dict[str, list[dict[str, Any]]] = {}
    quarterly_by_ticker: dict[str, list[dict[str, Any]]] = {}
    for row in all_ratios:
        tkr = str(row.pop("ticker"))
        ptype = str(row.pop("period_type"))
        if ptype == "ANNUAL":
            annual_by_ticker.setdefault(tkr, []).append(row)
        else:
            quarterly_by_ticker.setdefault(tkr, []).append(row)

    # Keep most recent 10 annual & 12 quarterly points per ticker for clean UI charts
    for tkr in list(annual_by_ticker):
        annual_by_ticker[tkr] = annual_by_ticker[tkr][-10:]
    for tkr in list(quarterly_by_ticker):
        quarterly_by_ticker[tkr] = quarterly_by_ticker[tkr][-12:]

    tot_silver = int(tot_silver_row[0]) if tot_silver_row else 0
    tot_quar = int(tot_quar_row[0]) if tot_quar_row else 0
    denom = tot_silver + tot_quar
    pass_rate = round((100.0 * tot_silver / denom), 2) if denom > 0 else 100.0

    peer_models = [PeerCompanyRow.model_validate(r) for r in peer_rows]
    briefs = generate_all_briefs(peer_models, gemini_api_key=gemini_api_key)

    raw_payload: dict[str, Any] = {
        "meta": {
            "generated_at_utc": generated_at_utc,
            "fx_usd_vnd": round(fx_rate, 2),
            "total_companies": len(peer_rows),
            "us_companies": sum(1 for r in peer_rows if r["market"] == "US"),
            "vn_companies": sum(1 for r in peer_rows if r["market"] == "VN"),
            "total_silver_filings": tot_silver,
            "total_quarantined_filings": tot_quar,
            "overall_contract_pass_rate_pct": pass_rate,
            "total_restatements_detected": int(tot_rest_row[0]) if tot_rest_row else 0,
            "material_restatements_detected": int(mat_rest_row[0]) if mat_rest_row else 0,
            "scd_type2_versions": scd_versions,
            "iceberg_snapshots": snapshots,
        },
        "peer_comparison": peer_rows,
        "annual_series_by_ticker": annual_by_ticker,
        "quarterly_series_by_ticker": quarterly_by_ticker,
        "restatements": restatement_rows,
        "dq_sla": dq_rows,
        "quarantine_samples": quarantine_samples,
        "briefs_by_ticker": {k: v.model_dump() for k, v in briefs.items()},
    }

    # Strict Producer-Consumer Schema Contract validation before emitting JSON!
    validated = DashboardPayloadContract.model_validate(raw_payload)
    payload_path = output_dir / "finpulse_payload.json"
    payload_path.write_text(validated.model_dump_json(indent=2), encoding="utf-8")

    logger.info(
        "serving_artifacts_exported",
        payload_path=str(payload_path),
        companies=validated.meta.total_companies,
        restatements=validated.meta.total_restatements_detected,
    )
    return payload_path


def main() -> None:
    parser = argparse.ArgumentParser(description="FinPulse Context End-to-End Gold Layer Builder")
    parser.add_argument(
        "--skip-ingest", action="store_true", help="Reuse existing Iceberg warehouse."
    )
    parser.add_argument("--tickers", type=str, default="", help="Optional comma-separated tickers.")
    parser.add_argument(
        "--inject-anomalies", action="store_true", help="Inject synthetic accounting anomalies."
    )
    args = parser.parse_args()

    settings = get_settings()
    if not args.skip_ingest:
        ticker_list = [t.strip().upper() for t in args.tickers.split(",") if t.strip()] or None
        run_ingestion(
            settings=settings, tickers=ticker_list, inject_anomalies=args.inject_anomalies
        )

    duckdb_path = settings.warehouse_path / "finpulse_dbt.duckdb"
    materialize_iceberg_to_duckdb(settings, duckdb_path)
    run_dbt_build(duckdb_path)
    payload_path = export_serving_artifacts(
        duckdb_path,
        output_dir=DASHBOARD_DATA_DIR,
        gemini_api_key=settings.gemini_api_key,
    )

    # Display crisp executive summary table
    contract = DashboardPayloadContract.model_validate_json(
        payload_path.read_text(encoding="utf-8")
    )
    tbl = Table(title="FinPulse Context — Gold Marts & Bitemporal Audit Summary")
    tbl.add_column("Metric", style="cyan")
    tbl.add_column("Value", justify="right", style="bold")
    meta = contract.meta
    tbl.add_row(
        "Companies in Gold Peer Mart",
        f"{meta.total_companies} ({meta.us_companies} US / {meta.vn_companies} VN30)",
    )
    tbl.add_row("Live FX (USD/VND)", f"{meta.fx_usd_vnd:,.2f}")
    tbl.add_row("Accounting Contract Pass Rate", f"{meta.overall_contract_pass_rate_pct}%")
    tbl.add_row(
        "Bitemporal Restatements Detected",
        f"{meta.total_restatements_detected} ({meta.material_restatements_detected} MATERIAL)",
    )
    tbl.add_row("SCD Type 2 Company Versions", str(meta.scd_type2_versions))
    tbl.add_row("Serving Payload Validated", str(payload_path))
    console.print(tbl)


if __name__ == "__main__":
    main()
