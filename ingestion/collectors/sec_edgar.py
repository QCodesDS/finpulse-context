"""US SEC EDGAR XBRL Company Facts collector with true bitemporal restatement preservation."""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, date, datetime
from typing import Any

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ingestion.config import MonitoredCompany
from ingestion.contracts import BronzeFilingRecord, compute_fact_id

logger = structlog.get_logger(__name__)

SEC_COMPANY_FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
MIN_FISCAL_YEAR = 2015

# Priority-ordered XBRL US-GAAP tag mappings per canonical metric
FLOW_TAG_MAP: dict[str, tuple[str, ...]] = {
    "revenue": (
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax",
        "SalesRevenueNet",
        "Revenues",
        "RevenuesNetOfInterestExpense",
        "InterestAndDividendIncomeOperating",
    ),
    "cost_of_revenue": (
        "CostOfGoodsAndServicesSold",
        "CostOfRevenue",
        "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
        "CostOfGoodsSold",
    ),
    "gross_profit": ("GrossProfit",),
    "operating_income": (
        "OperatingIncomeLoss",
        "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    ),
    "net_income": ("NetIncomeLoss", "ProfitLoss"),
    "eps": ("EarningsPerShareDiluted", "EarningsPerShareBasic"),
    "operating_cash_flow": (
        "NetCashProvidedByUsedInOperatingActivities",
        "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ),
    "capex": (
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "PaymentsToAcquireProductiveAssets",
        "CapitalExpendituresIncurredButNotYetPaid",
    ),
}

STOCK_TAG_MAP: dict[str, tuple[str, ...]] = {
    "total_assets": ("Assets",),
    "total_liabilities": ("Liabilities",),
    "liabilities_current": ("LiabilitiesCurrent",),
    "liabilities_noncurrent": ("LiabilitiesNoncurrent",),
    "stockholders_equity": (
        "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        "StockholdersEquity",
    ),
    "cash_and_equivalents": (
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "CashAndDueFromBanks",
    ),
    "short_term_debt": (
        "ShortTermBorrowings",
        "LongTermDebtCurrent",
        "CommercialPaper",
    ),
    "long_term_debt": (
        "LongTermDebtNoncurrent",
        "LongTermDebt",
        "LongTermDebtAndCapitalLeaseObligations",
    ),
}

ANNUAL_FORMS = {"10-K", "10-K/A"}
QUARTERLY_FORMS = {"10-Q", "10-Q/A"}


def _parse_iso_date(raw: Any) -> date | None:
    if not isinstance(raw, str) or len(raw) < 10:
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _classify_quarter(end_date: date, fp: str) -> str:
    if fp in {"Q1", "Q2", "Q3", "Q4"}:
        return fp
    month = end_date.month
    if month <= 3:
        return "Q1"
    if month <= 6:
        return "Q2"
    if month <= 9:
        return "Q3"
    return "Q4"


def parse_sec_company_facts(
    company: MonitoredCompany,
    payload: dict[str, Any],
    batch_id: str,
    now_utc: datetime | None = None,
    min_year: int = MIN_FISCAL_YEAR,
) -> list[dict[str, Any]]:
    """Extract bitemporal Annual & Quarterly facts from SEC EDGAR companyfacts JSON.

    Strict duration filtering prevents 3-month Q4 flows embedded inside 10-K filings from
    colliding with 12-month Full-Year totals. Grouping by (period_type, end_date, filed_date,
    accession_number) preserves historical restatements for downstream SCD Type 2 auditing.
    """
    ts_now = (now_utc or datetime.now(UTC)).astimezone(UTC)
    facts_root = payload.get("facts", {})
    us_gaap = facts_root.get("us-gaap", {}) if isinstance(facts_root, dict) else {}
    if not isinstance(us_gaap, dict):
        return []

    # Bucket key: (period_type, fiscal_period_end, filed_date, accession_number)
    buckets: dict[tuple[str, date, date, str], dict[str, Any]] = {}
    # Track highest-priority tag index already assigned per bucket+metric
    assigned_prio: dict[tuple[tuple[str, date, date, str], str], int] = {}

    def _ensure_bucket(
        period_type: str,
        end_dt: date,
        filed_dt: date,
        accn: str,
        form: str,
        fp_raw: str,
    ) -> dict[str, Any]:
        key = (period_type, end_dt, filed_dt, accn)
        if key not in buckets:
            fp = "FY" if period_type == "ANNUAL" else _classify_quarter(end_dt, fp_raw)
            buckets[key] = {
                "fact_id": compute_fact_id(
                    "sec_edgar", company.ticker, period_type, end_dt, filed_dt, accn
                ),
                "source": "sec_edgar",
                "ticker": company.ticker,
                "company_name": company.company_name,
                "market": company.market,
                "entity_type": company.entity_type,
                "currency": company.currency,
                "accounting_standard": company.accounting_standard,
                "fiscal_year": end_dt.year,
                "fiscal_period": fp,
                "period_type": period_type,
                "fiscal_period_end": end_dt,
                "filed_date": filed_dt,
                "form_type": form,
                "accession_number": accn,
                "is_restatement_filing": form.endswith("/A"),
                "revenue": None,
                "cost_of_revenue": None,
                "gross_profit": None,
                "operating_income": None,
                "net_income": None,
                "eps": None,
                "total_assets": None,
                "total_liabilities": None,
                "stockholders_equity": None,
                "cash_and_equivalents": None,
                "short_term_debt": None,
                "long_term_debt": None,
                "operating_cash_flow": None,
                "capex": None,
                "free_cash_flow": None,
                "balance_sheet_diff_pct": None,
                "ingested_at_utc": ts_now,
                "batch_id": batch_id,
                "_liab_cur": None,
                "_liab_noncur": None,
            }
        return buckets[key]

    # 1. Extract Flow metrics (Income Statement & Cash Flow) with strict duration checks
    for metric, tags in FLOW_TAG_MAP.items():
        unit_key = "USD/shares" if metric == "eps" else "USD"
        for prio, tag in enumerate(tags):
            tag_obj = us_gaap.get(tag)
            if not isinstance(tag_obj, dict):
                continue
            units = tag_obj.get("units", {})
            entries = units.get(unit_key, []) if isinstance(units, dict) else []
            for item in entries:
                form = str(item.get("form", ""))
                if form not in ANNUAL_FORMS and form not in QUARTERLY_FORMS:
                    continue
                start_dt = _parse_iso_date(item.get("start"))
                end_dt = _parse_iso_date(item.get("end"))
                filed_dt = _parse_iso_date(item.get("filed"))
                accn = str(item.get("accn", "")).strip()
                val = item.get("val")
                if not (start_dt and end_dt and filed_dt and accn) or not isinstance(
                    val, (int, float)
                ):
                    continue
                if end_dt.year < min_year:
                    continue

                duration_days = (end_dt - start_dt).days
                if form in ANNUAL_FORMS and 330 <= duration_days <= 385:
                    period_type = "ANNUAL"
                elif 75 <= duration_days <= 105:
                    period_type = "QUARTERLY"
                else:
                    # Skip 6-month / 9-month YTD cumulative rows or mismatched durations
                    continue

                bkey = (period_type, end_dt, filed_dt, accn)
                prev_prio = assigned_prio.get((bkey, metric))
                if prev_prio is not None and prev_prio <= prio:
                    continue

                row = _ensure_bucket(
                    period_type, end_dt, filed_dt, accn, form, str(item.get("fp", ""))
                )
                row[metric] = (
                    abs(float(val)) if metric in {"cost_of_revenue", "capex"} else float(val)
                )
                assigned_prio[(bkey, metric)] = prio

    # 2. Extract Stock metrics (Balance Sheet — point-in-time at end_dt)
    for metric, tags in STOCK_TAG_MAP.items():
        for prio, tag in enumerate(tags):
            tag_obj = us_gaap.get(tag)
            if not isinstance(tag_obj, dict):
                continue
            units = tag_obj.get("units", {})
            entries = units.get("USD", []) if isinstance(units, dict) else []
            for item in entries:
                form = str(item.get("form", ""))
                if form not in ANNUAL_FORMS and form not in QUARTERLY_FORMS:
                    continue
                end_dt = _parse_iso_date(item.get("end"))
                filed_dt = _parse_iso_date(item.get("filed"))
                accn = str(item.get("accn", "")).strip()
                val = item.get("val")
                if not (end_dt and filed_dt and accn) or not isinstance(val, (int, float)):
                    continue
                if end_dt.year < min_year:
                    continue

                period_type = "ANNUAL" if form in ANNUAL_FORMS else "QUARTERLY"
                bkey = (period_type, end_dt, filed_dt, accn)
                prev_prio = assigned_prio.get((bkey, metric))
                if prev_prio is not None and prev_prio <= prio:
                    continue

                row = _ensure_bucket(
                    period_type, end_dt, filed_dt, accn, form, str(item.get("fp", ""))
                )
                if metric == "liabilities_current":
                    row["_liab_cur"] = float(val)
                elif metric == "liabilities_noncurrent":
                    row["_liab_noncur"] = float(val)
                else:
                    row[metric] = float(val)
                assigned_prio[(bkey, metric)] = prio

    # 3. Post-process derived metrics & prune sparse comparative stub rows
    results: list[dict[str, Any]] = []
    for row in buckets.values():
        liab_cur = row.pop("_liab_cur")
        liab_noncur = row.pop("_liab_noncur")
        if row["total_liabilities"] is None and liab_cur is not None and liab_noncur is not None:
            row["total_liabilities"] = liab_cur + liab_noncur

        # Derive Free Cash Flow = Operating Cash Flow - CapEx
        if row["operating_cash_flow"] is not None and row["capex"] is not None:
            row["free_cash_flow"] = round(row["operating_cash_flow"] - abs(row["capex"]), 2)

        # Keep meaningful statement rows (skip footnote-only comparative fragments)
        core_count = sum(
            row[m] is not None
            for m in ("revenue", "net_income", "total_assets", "operating_cash_flow")
        )
        if core_count >= 1:
            results.append(row)

    results.sort(
        key=lambda r: (
            r["period_type"],
            r["fiscal_period_end"],
            r["filed_date"],
            r["accession_number"],
        )
    )
    return results


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True,
)
def _fetch_sec_json(cik: str, user_agent: str) -> dict[str, Any]:
    url = SEC_COMPANY_FACTS_URL.format(cik=cik)
    with httpx.Client(
        headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"},
        timeout=30.0,
    ) as client:
        resp = client.get(url)
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        return data


def collect_sec_company(
    company: MonitoredCompany,
    batch_id: str,
    user_agent: str,
) -> tuple[list[BronzeFilingRecord], list[dict[str, Any]]]:
    """Fetch and parse one US company's SEC EDGAR XBRL Company Facts."""
    if not company.sec_cik:
        return [], []

    now_utc = datetime.now(UTC)
    try:
        payload = _fetch_sec_json(company.sec_cik, user_agent=user_agent)
        # Be polite to SEC EDGAR rate limits (10 req/s max)
        time.sleep(0.15)
    except Exception as exc:
        logger.error("sec_edgar_fetch_failed", ticker=company.ticker, error=str(exc))
        return [], []

    facts = parse_sec_company_facts(company, payload, batch_id=batch_id, now_utc=now_utc)
    us_gaap = payload.get("facts", {}).get("us-gaap", {})
    bronze_summary = {
        "cik": company.sec_cik,
        "entityName": payload.get("entityName", company.company_name),
        "us_gaap_tag_count": len(us_gaap) if isinstance(us_gaap, dict) else 0,
        "extracted_bitemporal_rows": len(facts),
        "sample_accessions": sorted({f["accession_number"] for f in facts})[-10:],
    }
    bronze_json = json.dumps(bronze_summary, separators=(",", ":"))
    bronze_id = hashlib.sha256(f"sec_edgar|{company.ticker}|{batch_id}".encode()).hexdigest()[:32]
    bronze = [
        BronzeFilingRecord(
            bronze_id=bronze_id,
            source="sec_edgar",
            ticker=company.ticker,
            market="US",
            section="COMPANY_FACTS_SUMMARY",
            payload_json=bronze_json,
            ingested_at_utc=now_utc,
            batch_id=batch_id,
        )
    ]

    logger.info("sec_edgar_collected", ticker=company.ticker, rows=len(facts))
    return bronze, facts
