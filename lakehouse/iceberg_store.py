"""Apache Iceberg v2 Lakehouse storage manager (Dual-Mode: local | minio | aws)."""

from __future__ import annotations

import contextlib
from typing import Any

import pyarrow as pa
import structlog
from pyiceberg.catalog import Catalog, load_catalog
from pyiceberg.exceptions import NamespaceAlreadyExistsError, NoSuchTableError
from pyiceberg.partitioning import PartitionField, PartitionSpec
from pyiceberg.schema import Schema
from pyiceberg.table import Table
from pyiceberg.transforms import IdentityTransform
from pyiceberg.types import (
    BooleanType,
    DateType,
    DoubleType,
    IntegerType,
    NestedField,
    StringType,
    TimestamptzType,
)

from ingestion.config import Settings
from ingestion.contracts import (
    BronzeFilingRecord,
    FinancialStatementFact,
    FxRateRecord,
    QuarantineAccountingRecord,
)

logger = structlog.get_logger(__name__)

NAMESPACE = "finpulse"
BRONZE_TABLE = f"{NAMESPACE}.bronze_filings_raw"
SILVER_TABLE = f"{NAMESPACE}.silver_financial_facts"
QUARANTINE_TABLE = f"{NAMESPACE}.quarantine_accounting_errors"
FX_TABLE = f"{NAMESPACE}.fx_rates_daily"

BRONZE_ICEBERG_SCHEMA = Schema(
    NestedField(1, "bronze_id", StringType(), required=True),
    NestedField(2, "source", StringType(), required=True),
    NestedField(3, "ticker", StringType(), required=True),
    NestedField(4, "market", StringType(), required=True),
    NestedField(5, "section", StringType(), required=True),
    NestedField(6, "payload_json", StringType(), required=True),
    NestedField(7, "ingested_at_utc", TimestamptzType(), required=True),
    NestedField(8, "batch_id", StringType(), required=True),
)

SILVER_ICEBERG_SCHEMA = Schema(
    NestedField(1, "fact_id", StringType(), required=True),
    NestedField(2, "source", StringType(), required=True),
    NestedField(3, "ticker", StringType(), required=True),
    NestedField(4, "company_name", StringType(), required=True),
    NestedField(5, "market", StringType(), required=True),
    NestedField(6, "entity_type", StringType(), required=True),
    NestedField(7, "currency", StringType(), required=True),
    NestedField(8, "accounting_standard", StringType(), required=True),
    NestedField(9, "fiscal_year", IntegerType(), required=True),
    NestedField(10, "fiscal_period", StringType(), required=True),
    NestedField(11, "period_type", StringType(), required=True),
    NestedField(12, "fiscal_period_end", DateType(), required=True),
    NestedField(13, "filed_date", DateType(), required=True),
    NestedField(14, "form_type", StringType(), required=True),
    NestedField(15, "accession_number", StringType(), required=True),
    NestedField(16, "is_restatement_filing", BooleanType(), required=True),
    NestedField(17, "revenue", DoubleType(), required=False),
    NestedField(18, "cost_of_revenue", DoubleType(), required=False),
    NestedField(19, "gross_profit", DoubleType(), required=False),
    NestedField(20, "operating_income", DoubleType(), required=False),
    NestedField(21, "net_income", DoubleType(), required=False),
    NestedField(22, "eps", DoubleType(), required=False),
    NestedField(23, "total_assets", DoubleType(), required=False),
    NestedField(24, "total_liabilities", DoubleType(), required=False),
    NestedField(25, "stockholders_equity", DoubleType(), required=False),
    NestedField(26, "cash_and_equivalents", DoubleType(), required=False),
    NestedField(27, "short_term_debt", DoubleType(), required=False),
    NestedField(28, "long_term_debt", DoubleType(), required=False),
    NestedField(29, "operating_cash_flow", DoubleType(), required=False),
    NestedField(30, "capex", DoubleType(), required=False),
    NestedField(31, "free_cash_flow", DoubleType(), required=False),
    NestedField(32, "balance_sheet_diff_pct", DoubleType(), required=False),
    NestedField(33, "ingested_at_utc", TimestamptzType(), required=True),
    NestedField(34, "batch_id", StringType(), required=True),
)

QUARANTINE_ICEBERG_SCHEMA = Schema(
    NestedField(1, "quarantine_id", StringType(), required=True),
    NestedField(2, "source", StringType(), required=True),
    NestedField(3, "ticker", StringType(), required=True),
    NestedField(4, "fiscal_period_end", StringType(), required=True),
    NestedField(5, "filed_date", StringType(), required=True),
    NestedField(6, "failure_reason", StringType(), required=True),
    NestedField(7, "raw_payload_json", StringType(), required=True),
    NestedField(8, "quarantined_at_utc", TimestamptzType(), required=True),
    NestedField(9, "batch_id", StringType(), required=True),
)

FX_ICEBERG_SCHEMA = Schema(
    NestedField(1, "rate_date", DateType(), required=True),
    NestedField(2, "base_currency", StringType(), required=True),
    NestedField(3, "quote_currency", StringType(), required=True),
    NestedField(4, "rate", DoubleType(), required=True),
    NestedField(5, "source", StringType(), required=True),
    NestedField(6, "ingested_at_utc", TimestamptzType(), required=True),
)

BRONZE_ARROW_SCHEMA = pa.schema(
    [
        pa.field("bronze_id", pa.string(), nullable=False),
        pa.field("source", pa.string(), nullable=False),
        pa.field("ticker", pa.string(), nullable=False),
        pa.field("market", pa.string(), nullable=False),
        pa.field("section", pa.string(), nullable=False),
        pa.field("payload_json", pa.string(), nullable=False),
        pa.field("ingested_at_utc", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("batch_id", pa.string(), nullable=False),
    ]
)

SILVER_ARROW_SCHEMA = pa.schema(
    [
        pa.field("fact_id", pa.string(), nullable=False),
        pa.field("source", pa.string(), nullable=False),
        pa.field("ticker", pa.string(), nullable=False),
        pa.field("company_name", pa.string(), nullable=False),
        pa.field("market", pa.string(), nullable=False),
        pa.field("entity_type", pa.string(), nullable=False),
        pa.field("currency", pa.string(), nullable=False),
        pa.field("accounting_standard", pa.string(), nullable=False),
        pa.field("fiscal_year", pa.int32(), nullable=False),
        pa.field("fiscal_period", pa.string(), nullable=False),
        pa.field("period_type", pa.string(), nullable=False),
        pa.field("fiscal_period_end", pa.date32(), nullable=False),
        pa.field("filed_date", pa.date32(), nullable=False),
        pa.field("form_type", pa.string(), nullable=False),
        pa.field("accession_number", pa.string(), nullable=False),
        pa.field("is_restatement_filing", pa.bool_(), nullable=False),
        pa.field("revenue", pa.float64(), nullable=True),
        pa.field("cost_of_revenue", pa.float64(), nullable=True),
        pa.field("gross_profit", pa.float64(), nullable=True),
        pa.field("operating_income", pa.float64(), nullable=True),
        pa.field("net_income", pa.float64(), nullable=True),
        pa.field("eps", pa.float64(), nullable=True),
        pa.field("total_assets", pa.float64(), nullable=True),
        pa.field("total_liabilities", pa.float64(), nullable=True),
        pa.field("stockholders_equity", pa.float64(), nullable=True),
        pa.field("cash_and_equivalents", pa.float64(), nullable=True),
        pa.field("short_term_debt", pa.float64(), nullable=True),
        pa.field("long_term_debt", pa.float64(), nullable=True),
        pa.field("operating_cash_flow", pa.float64(), nullable=True),
        pa.field("capex", pa.float64(), nullable=True),
        pa.field("free_cash_flow", pa.float64(), nullable=True),
        pa.field("balance_sheet_diff_pct", pa.float64(), nullable=True),
        pa.field("ingested_at_utc", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("batch_id", pa.string(), nullable=False),
    ]
)

QUARANTINE_ARROW_SCHEMA = pa.schema(
    [
        pa.field("quarantine_id", pa.string(), nullable=False),
        pa.field("source", pa.string(), nullable=False),
        pa.field("ticker", pa.string(), nullable=False),
        pa.field("fiscal_period_end", pa.string(), nullable=False),
        pa.field("filed_date", pa.string(), nullable=False),
        pa.field("failure_reason", pa.string(), nullable=False),
        pa.field("raw_payload_json", pa.string(), nullable=False),
        pa.field("quarantined_at_utc", pa.timestamp("us", tz="UTC"), nullable=False),
        pa.field("batch_id", pa.string(), nullable=False),
    ]
)

FX_ARROW_SCHEMA = pa.schema(
    [
        pa.field("rate_date", pa.date32(), nullable=False),
        pa.field("base_currency", pa.string(), nullable=False),
        pa.field("quote_currency", pa.string(), nullable=False),
        pa.field("rate", pa.float64(), nullable=False),
        pa.field("source", pa.string(), nullable=False),
        pa.field("ingested_at_utc", pa.timestamp("us", tz="UTC"), nullable=False),
    ]
)


def _build_catalog(settings: Settings) -> Catalog:
    if settings.storage_mode == "aws":
        return load_catalog(
            "finpulse_aws",
            **{
                "type": "glue",
                "s3.region": settings.s3_region,
                "warehouse": f"s3://{settings.s3_bucket}/iceberg",
            },
        )

    warehouse_dir = settings.warehouse_path
    warehouse_dir.mkdir(parents=True, exist_ok=True)
    db_path = warehouse_dir / "iceberg_catalog.db"
    # Cross-platform file URI (file://E:/... on Windows, file:///home/... on Linux)
    warehouse_uri = f"file://{warehouse_dir.as_posix()}"

    if settings.storage_mode == "minio":
        return load_catalog(
            "finpulse_minio",
            **{
                "type": "sql",
                "uri": f"sqlite:///{db_path.as_posix()}",
                "warehouse": f"s3://{settings.s3_bucket}/iceberg",
                "s3.endpoint": settings.s3_endpoint_url,
                "s3.region": settings.s3_region,
            },
        )

    return load_catalog(
        "finpulse_local",
        **{
            "type": "sql",
            "uri": f"sqlite:///{db_path.as_posix()}",
            "warehouse": warehouse_uri,
        },
    )


class FinPulseLakehouse:
    """Manages ACID Apache Iceberg v2 tables for FinPulse Context."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.catalog = _build_catalog(settings)
        self._bootstrap_tables()

    def _bootstrap_tables(self) -> None:
        with contextlib.suppress(NamespaceAlreadyExistsError):
            self.catalog.create_namespace(NAMESPACE)

        self._ensure_table(
            BRONZE_TABLE,
            BRONZE_ICEBERG_SCHEMA,
            PartitionSpec(
                PartitionField(
                    source_id=4, field_id=1000, transform=IdentityTransform(), name="market"
                )
            ),
        )
        self._ensure_table(
            SILVER_TABLE,
            SILVER_ICEBERG_SCHEMA,
            PartitionSpec(
                PartitionField(
                    source_id=5, field_id=1000, transform=IdentityTransform(), name="market"
                )
            ),
        )
        self._ensure_table(
            QUARANTINE_TABLE,
            QUARANTINE_ICEBERG_SCHEMA,
            PartitionSpec(
                PartitionField(
                    source_id=3, field_id=1000, transform=IdentityTransform(), name="ticker"
                )
            ),
        )
        self._ensure_table(FX_TABLE, FX_ICEBERG_SCHEMA, PartitionSpec())

    def _ensure_table(self, name: str, schema: Schema, spec: PartitionSpec) -> Table:
        try:
            return self.catalog.load_table(name)
        except NoSuchTableError:
            return self.catalog.create_table(
                identifier=name,
                schema=schema,
                partition_spec=spec,
                properties={"format-version": "2"},
            )

    @property
    def bronze_table(self) -> Table:
        return self.catalog.load_table(BRONZE_TABLE)

    @property
    def silver_table(self) -> Table:
        return self.catalog.load_table(SILVER_TABLE)

    @property
    def quarantine_table(self) -> Table:
        return self.catalog.load_table(QUARANTINE_TABLE)

    @property
    def fx_table(self) -> Table:
        return self.catalog.load_table(FX_TABLE)

    def append_bronze(self, records: list[BronzeFilingRecord]) -> int:
        if not records:
            return 0
        arrow_tbl = pa.Table.from_pylist(
            [r.model_dump() for r in records], schema=BRONZE_ARROW_SCHEMA
        )
        self.bronze_table.append(arrow_tbl)
        return len(records)

    def append_silver_idempotent(self, records: list[FinancialStatementFact]) -> int:
        """Append only unseen deterministic fact_ids so re-runs never duplicate bitemporal rows."""
        if not records:
            return 0

        # Deduplicate inside the incoming batch first
        dedup_incoming: dict[str, FinancialStatementFact] = {}
        for rec in records:
            dedup_incoming[rec.fact_id] = rec

        tbl = self.silver_table
        existing_ids: set[str] = set()
        if tbl.current_snapshot() is not None:
            existing_arrow = tbl.scan(selected_fields=("fact_id",)).to_arrow()
            if existing_arrow.num_rows > 0:
                existing_ids = set(existing_arrow.column("fact_id").to_pylist())

        new_rows = [
            rec.model_dump() for fid, rec in dedup_incoming.items() if fid not in existing_ids
        ]
        if not new_rows:
            return 0

        arrow_tbl = pa.Table.from_pylist(new_rows, schema=SILVER_ARROW_SCHEMA)
        tbl.append(arrow_tbl)
        return len(new_rows)

    def append_quarantine(self, records: list[QuarantineAccountingRecord]) -> int:
        """Append only unseen quarantine_ids so pipeline retries never duplicate DLQ rows."""
        if not records:
            return 0
        dedup_incoming = {r.quarantine_id: r for r in records}
        tbl = self.quarantine_table
        existing_ids: set[str] = set()
        if tbl.current_snapshot() is not None:
            existing_arrow = tbl.scan(selected_fields=("quarantine_id",)).to_arrow()
            if existing_arrow.num_rows > 0:
                existing_ids = set(existing_arrow.column("quarantine_id").to_pylist())
        new_rows = [r.model_dump() for qid, r in dedup_incoming.items() if qid not in existing_ids]
        if not new_rows:
            return 0
        arrow_tbl = pa.Table.from_pylist(new_rows, schema=QUARANTINE_ARROW_SCHEMA)
        tbl.append(arrow_tbl)
        return len(new_rows)

    def upsert_fx_rate(self, record: FxRateRecord) -> int:
        """Append FX rate if today's date + source has not been recorded yet."""
        tbl = self.fx_table
        if tbl.current_snapshot() is not None:
            existing = tbl.scan(selected_fields=("rate_date", "source")).to_arrow().to_pylist()
            if any(
                r["rate_date"] == record.rate_date and r["source"] == record.source
                for r in existing
            ):
                return 0
        arrow_tbl = pa.Table.from_pylist([record.model_dump()], schema=FX_ARROW_SCHEMA)
        tbl.append(arrow_tbl)
        return 1

    def table_counts(self) -> dict[str, Any]:
        counts: dict[str, Any] = {}
        for label, tbl in (
            ("bronze", self.bronze_table),
            ("silver", self.silver_table),
            ("quarantine", self.quarantine_table),
            ("fx", self.fx_table),
        ):
            snap = tbl.current_snapshot()
            counts[label] = {
                "rows": tbl.scan().to_arrow().num_rows if snap is not None else 0,
                "snapshot_id": str(snap.snapshot_id) if snap is not None else "none",
            }
        return counts
