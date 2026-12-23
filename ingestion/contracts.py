"""Pydantic Accounting Data Contracts & Quarantine DLQ splitter for financial filings."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

SourceSystem = Literal["sec_edgar", "vietcap_vn30"]
FiscalPeriod = Literal["FY", "Q1", "Q2", "Q3", "Q4"]
PeriodType = Literal["ANNUAL", "QUARTERLY"]

# Accounting equation tolerance (3% allows minor mezzanine/non-controlling rounding lines
# across US GAAP & VAS while strictly blocking corrupt, mis-scaled, or broken filings)
BALANCE_SHEET_TOLERANCE_PCT = 0.03
GROSS_PROFIT_TOLERANCE_PCT = 0.03


def compute_fact_id(
    source: str,
    ticker: str,
    period_type: str,
    fiscal_period_end: date,
    filed_date: date,
    accession_number: str,
) -> str:
    """Deterministic SHA-256 primary key preserving every distinct bitemporal filing."""
    raw = (
        f"{source}|{ticker.upper()}|{period_type}|"
        f"{fiscal_period_end.isoformat()}|{filed_date.isoformat()}|{accession_number}"
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


class BronzeFilingRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bronze_id: str
    source: SourceSystem
    ticker: str
    market: Literal["US", "VN"]
    section: str
    payload_json: str
    ingested_at_utc: datetime
    batch_id: str


class FxRateRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rate_date: date
    base_currency: Literal["USD"] = "USD"
    quote_currency: Literal["VND"] = "VND"
    rate: float = Field(gt=15000.0, lt=40000.0)
    source: str
    ingested_at_utc: datetime


class FinancialStatementFact(BaseModel):
    """Canonical Bitemporal Financial Statement Fact validated by Accounting Data Contracts."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str
    source: SourceSystem
    ticker: str
    company_name: str
    market: Literal["US", "VN"]
    entity_type: Literal["CORPORATE", "BANK"]
    currency: Literal["USD", "VND"]
    accounting_standard: Literal["US_GAAP", "VAS"]

    fiscal_year: int = Field(ge=2005, le=2035)
    fiscal_period: FiscalPeriod
    period_type: PeriodType
    fiscal_period_end: date
    filed_date: date
    form_type: str
    accession_number: str
    is_restatement_filing: bool = False

    # Income Statement (native currency: full USD or full VND)
    revenue: float | None = None
    cost_of_revenue: float | None = None
    gross_profit: float | None = None
    operating_income: float | None = None
    net_income: float | None = None
    eps: float | None = None

    # Balance Sheet (point-in-time at fiscal_period_end)
    total_assets: float | None = None
    total_liabilities: float | None = None
    stockholders_equity: float | None = None
    cash_and_equivalents: float | None = None
    short_term_debt: float | None = None
    long_term_debt: float | None = None

    # Cash Flow Statement
    operating_cash_flow: float | None = None
    capex: float | None = None
    free_cash_flow: float | None = None

    # Accounting Audit Diagnostics
    balance_sheet_diff_pct: float | None = None
    ingested_at_utc: datetime
    batch_id: str

    @model_validator(mode="after")
    def validate_accounting_contracts(self) -> FinancialStatementFact:
        # 1. At least one core financial metric must be populated
        if self.revenue is None and self.net_income is None and self.total_assets is None:
            raise ValueError("Empty financial filing: revenue, net_income, and total_assets null")

        # 2. Bitemporal sanity: cannot file a report before period end (allow 5d slip)
        if self.filed_date < (self.fiscal_period_end - timedelta(days=5)):
            raise ValueError(
                f"Temporal violation: filed_date ({self.filed_date}) precedes "
                f"fiscal_period_end ({self.fiscal_period_end})"
            )

        # 3. Assets must be strictly positive when reported
        if self.total_assets is not None and self.total_assets <= 0:
            raise ValueError(f"Physical invariant violated: total_assets={self.total_assets} <= 0")

        # 4. Corporate revenue cannot be negative
        if self.entity_type == "CORPORATE" and self.revenue is not None and self.revenue < 0:
            raise ValueError(f"Corporate revenue cannot be negative: revenue={self.revenue}")

        # 5. Fundamental Accounting Equation: Total Assets ≈ Total Liabilities + Stockholders Equity
        if (
            self.total_assets is not None
            and self.total_liabilities is not None
            and self.stockholders_equity is not None
        ):
            rhs = self.total_liabilities + self.stockholders_equity
            diff_pct = abs(self.total_assets - rhs) / self.total_assets
            self.balance_sheet_diff_pct = round(diff_pct * 100.0, 4)
            if diff_pct > BALANCE_SHEET_TOLERANCE_PCT:
                raise ValueError(
                    f"Balance Sheet equation failed: Assets ({self.total_assets:,.0f}) != "
                    f"Liabilities + Equity ({rhs:,.0f}), diff={diff_pct * 100:.2f}% > 3.0%"
                )

        # 6. Corporate Gross Profit Identity: Gross Profit ≈ Revenue - Cost of Revenue
        if (
            self.entity_type == "CORPORATE"
            and self.revenue is not None
            and self.revenue > 0
            and self.cost_of_revenue is not None
            and self.gross_profit is not None
        ):
            expected_gp = self.revenue - abs(self.cost_of_revenue)
            gp_diff_pct = abs(self.gross_profit - expected_gp) / self.revenue
            if gp_diff_pct > GROSS_PROFIT_TOLERANCE_PCT:
                raise ValueError(
                    f"Gross Profit identity failed: reported={self.gross_profit:,.0f} vs "
                    f"revenue - cogs={expected_gp:,.0f} (diff={gp_diff_pct * 100:.2f}%)"
                )

        return self


class QuarantineAccountingRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quarantine_id: str
    source: str
    ticker: str
    fiscal_period_end: str
    filed_date: str
    failure_reason: str
    raw_payload_json: str
    quarantined_at_utc: datetime
    batch_id: str


def _json_default(obj: Any) -> str:
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    return str(obj)


def validate_and_split_filings(
    raw_rows: list[dict[str, Any]],
    batch_id: str,
) -> tuple[list[FinancialStatementFact], list[QuarantineAccountingRecord]]:
    """Validate raw financial records against Accounting Data Contracts; route failures to DLQ."""
    valid: list[FinancialStatementFact] = []
    quarantined: list[QuarantineAccountingRecord] = []
    now_utc = datetime.now(UTC)

    for idx, row in enumerate(raw_rows):
        try:
            fact = FinancialStatementFact.model_validate(row)
            valid.append(fact)
        except ValidationError as exc:
            first_err = exc.errors()[0]
            loc = ".".join(str(x) for x in first_err.get("loc", []))
            msg = first_err.get("msg", "validation_error")
            reason = f"{loc}: {msg}" if loc else msg

            raw_json = json.dumps(row, default=_json_default, separators=(",", ":"))
            qid = hashlib.sha256(f"{batch_id}|{idx}|{raw_json}".encode()).hexdigest()[:32]
            quarantined.append(
                QuarantineAccountingRecord(
                    quarantine_id=qid,
                    source=str(row.get("source", "unknown")),
                    ticker=str(row.get("ticker", "UNKNOWN")),
                    fiscal_period_end=str(row.get("fiscal_period_end", "")),
                    filed_date=str(row.get("filed_date", "")),
                    failure_reason=reason[:300],
                    raw_payload_json=raw_json,
                    quarantined_at_utc=now_utc,
                    batch_id=batch_id,
                )
            )

    return valid, quarantined
