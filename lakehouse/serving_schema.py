"""Producer-Consumer Schema Contract for the FinPulse Gold JSON serving payload.

Validated before writing `dashboard/data/finpulse_payload.json` so dbt Gold schema changes
can never silently break downstream Web UI or MCP Server consumers.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class IcebergSnapshotSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    table_name: str
    snapshot_id: str
    row_count: int = Field(ge=0)
    exported_at_utc: str


class PayloadMeta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    generated_at_utc: str
    fx_usd_vnd: float = Field(gt=0)
    total_companies: int = Field(ge=1)
    us_companies: int = Field(ge=0)
    vn_companies: int = Field(ge=0)
    total_silver_filings: int = Field(ge=0)
    total_quarantined_filings: int = Field(ge=0)
    overall_contract_pass_rate_pct: float = Field(ge=0.0, le=100.0)
    total_restatements_detected: int = Field(ge=0)
    material_restatements_detected: int = Field(ge=0)
    scd_type2_versions: int = Field(ge=0)
    iceberg_snapshots: list[IcebergSnapshotSummary]


class PeerCompanyRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    company_name: str
    company_name_vi: str
    market: Literal["US", "VN"]
    exchange: str
    sector: str
    sector_vi: str
    entity_type: Literal["CORPORATE", "BANK"]
    currency: Literal["USD", "VND"]
    accounting_standard: Literal["US_GAAP", "VAS"]
    accounting_quality_tier: str
    latest_fiscal_year: int
    latest_period_end: str
    latest_filed_date: str
    latest_accession_number: str
    revenue: float | None = None
    net_income: float | None = None
    total_assets: float | None = None
    stockholders_equity: float | None = None
    free_cash_flow: float | None = None
    revenue_usd_m: float | None = None
    net_income_usd_m: float | None = None
    total_assets_usd_m: float | None = None
    free_cash_flow_usd_m: float | None = None
    revenue_vnd_bn: float | None = None
    net_income_vnd_bn: float | None = None
    revenue_yoy_growth_pct: float | None = None
    net_income_yoy_growth_pct: float | None = None
    gross_margin_pct: float | None = None
    operating_margin_pct: float | None = None
    net_margin_pct: float | None = None
    roe_pct: float | None = None
    roa_pct: float | None = None
    debt_to_equity: float | None = None
    fcf_margin_pct: float | None = None
    financial_health_score: int = Field(ge=0, le=100)
    health_grade: Literal["STRONG", "SOLID", "WATCH", "WEAK"]
    total_restatements: int = Field(ge=0)
    material_restatements: int = Field(ge=0)
    last_restatement_date: str | None = None
    market_health_rank: int = Field(ge=1)


class PeriodRatioPoint(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fiscal_year: int
    fiscal_period: str
    fiscal_period_end: str
    latest_filed_date: str
    latest_accession_number: str
    filing_versions_count: int = Field(ge=1)
    revenue_usd_m: float | None = None
    net_income_usd_m: float | None = None
    free_cash_flow_usd_m: float | None = None
    revenue_vnd_bn: float | None = None
    net_income_vnd_bn: float | None = None
    revenue_yoy_growth_pct: float | None = None
    gross_margin_pct: float | None = None
    net_margin_pct: float | None = None
    roe_pct: float | None = None
    debt_to_equity: float | None = None
    fcf_margin_pct: float | None = None
    financial_health_score: int = Field(ge=0, le=100)
    health_grade: Literal["STRONG", "SOLID", "WATCH", "WEAK"]


class RestatementAuditRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    audit_id: str
    ticker: str
    company_name: str
    market: Literal["US", "VN"]
    currency: Literal["USD", "VND"]
    period_type: Literal["ANNUAL", "QUARTERLY"]
    fiscal_year: int
    fiscal_period: str
    fiscal_period_end: str
    metric_name: str
    initial_filed_date: str
    initial_form_type: str
    initial_accession_number: str
    as_reported_value: float
    restated_filed_date: str
    restated_form_type: str
    restated_accession_number: str
    as_restated_value: float
    delta_value: float
    delta_pct: float
    days_to_restatement: int = Field(ge=1)
    severity: Literal["MINOR", "MODERATE", "MATERIAL"]


class AccountingDqSlaRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    company_name: str
    market: Literal["US", "VN"]
    accounting_standard: Literal["US_GAAP", "VAS"]
    clean_filings: int = Field(ge=0)
    quarantined_filings: int = Field(ge=0)
    contract_pass_rate_pct: float | None = None
    avg_bs_diff_pct: float = Field(ge=0.0)
    max_bs_diff_pct: float = Field(ge=0.0)
    latest_filed_date: str | None = None
    quality_tier: str
    sla_status: Literal["HEALTHY", "DEGRADED", "NO_DATA"]


class QuarantineSampleRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    source: str
    fiscal_period_end: str
    filed_date: str
    failure_reason: str


class CompanyBriefRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str
    generation_mode: Literal["gemini_verified", "deterministic_audited", "deterministic_fallback"]
    guardrail_passed: bool
    summary_vi: str
    summary_en: str
    strengths_vi: list[str]
    strengths_en: list[str]
    risks_vi: list[str]
    risks_en: list[str]
    citation: str


class DashboardPayloadContract(BaseModel):
    """Canonical schema contract shared between Gold builder, Web UI & MCP Server."""

    model_config = ConfigDict(extra="forbid")

    meta: PayloadMeta
    peer_comparison: list[PeerCompanyRow]
    annual_series_by_ticker: dict[str, list[PeriodRatioPoint]]
    quarterly_series_by_ticker: dict[str, list[PeriodRatioPoint]]
    restatements: list[RestatementAuditRow]
    dq_sla: list[AccountingDqSlaRow]
    quarantine_samples: list[QuarantineSampleRow]
    briefs_by_ticker: dict[str, CompanyBriefRow] = Field(default_factory=dict)
