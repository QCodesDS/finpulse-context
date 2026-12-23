"""Vietnam VN30 Financial Statements collector (Vietcap IQ Insight public API · VAS · VND)."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime
from typing import Any

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ingestion.config import MonitoredCompany
from ingestion.contracts import BronzeFilingRecord, compute_fact_id

logger = structlog.get_logger(__name__)

VIETCAP_FS_URL = (
    "https://iq.vietcap.com.vn/api/iq-insight-service/v1/company/{ticker}/financial-statement"
)
VIETCAP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Origin": "https://trading.vietcap.com.vn",
    "Referer": "https://trading.vietcap.com.vn/",
}


def _to_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    return None


def _period_end_date(year: int, length_report: int) -> tuple[str, str, date] | None:
    """Convert Vietcap (yearReport, lengthReport) into (period_type, fiscal_period, end_date)."""
    if length_report == 5:
        return "ANNUAL", "FY", date(year, 12, 31)
    quarter_ends: dict[int, tuple[str, date]] = {
        1: ("Q1", date(year, 3, 31)),
        2: ("Q2", date(year, 6, 30)),
        3: ("Q3", date(year, 9, 30)),
        4: ("Q4", date(year, 12, 31)),
    }
    if length_report in quarter_ends:
        fp, end_dt = quarter_ends[length_report]
        return "QUARTERLY", fp, end_dt
    return None


def _resolve_filed_date(row: dict[str, Any], period_end: date) -> date:
    """Resolve Vietcap publicDate / updateDate relative to period_end."""
    for key in ("publicDate", "updateDate", "createDate"):
        raw = row.get(key)
        if isinstance(raw, str) and len(raw) >= 10:
            try:
                dt = date.fromisoformat(raw[:10])
                if dt >= period_end:
                    return dt
            except ValueError:
                continue
    # Default statutory filing date (~30 days after period close) if missing
    return date(
        period_end.year + (1 if period_end.month == 12 else 0), (period_end.month % 12) + 1, 28
    )


def parse_vietcap_statements(
    company: MonitoredCompany,
    income_data: dict[str, Any],
    balance_data: dict[str, Any],
    cashflow_data: dict[str, Any],
    batch_id: str,
    now_utc: datetime | None = None,
    max_quarters: int = 12,
) -> list[dict[str, Any]]:
    """Join Vietcap IS + BS + CF sections into canonical VAS financial facts (Corporate & Bank)."""
    ts_now = (now_utc or datetime.now(UTC)).astimezone(UTC)
    is_bank = company.entity_type == "BANK"

    def _index_rows(section_data: dict[str, Any]) -> dict[tuple[int, int], dict[str, Any]]:
        indexed: dict[tuple[int, int], dict[str, Any]] = {}
        years = section_data.get("years", [])
        quarters = section_data.get("quarters", [])
        if isinstance(years, list):
            for r in years:
                yr, lr = r.get("yearReport"), r.get("lengthReport")
                if isinstance(yr, int) and isinstance(lr, int):
                    indexed[(yr, lr)] = r
        if isinstance(quarters, list):
            # Keep most recent N quarters for clean dashboard & ratio granularity
            sorted_q = sorted(
                [
                    q
                    for q in quarters
                    if isinstance(q.get("yearReport"), int)
                    and isinstance(q.get("lengthReport"), int)
                ],
                key=lambda x: (x["yearReport"], x["lengthReport"]),
                reverse=True,
            )[:max_quarters]
            for r in sorted_q:
                indexed[(r["yearReport"], r["lengthReport"])] = r
        return indexed

    is_map = _index_rows(income_data)
    bs_map = _index_rows(balance_data)
    cf_map = _index_rows(cashflow_data)

    all_keys = sorted(set(is_map) | set(bs_map) | set(cf_map))
    results: list[dict[str, Any]] = []

    for yr, lr in all_keys:
        period_info = _period_end_date(yr, lr)
        if not period_info:
            continue
        period_type, fp, end_dt = period_info
        is_row = is_map.get((yr, lr), {})
        bs_row = bs_map.get((yr, lr), {})
        cf_row = cf_map.get((yr, lr), {})

        meta_source = is_row or bs_row or cf_row
        filed_dt = _resolve_filed_date(meta_source, end_dt)
        accn = f"VN-{company.ticker}-{yr}-{fp}"

        # Income Statement (Corporate vs Bank field codes verified via Vietcap /metrics)
        if is_bank:
            revenue = _to_float(is_row.get("isb38"))  # Total Operating Income
            cost_of_revenue = None
            gross_profit = None
            operating_income = _to_float(is_row.get("isb40"))
        else:
            revenue = _to_float(is_row.get("isa3"))  # Net Sales
            raw_cogs = _to_float(is_row.get("isa4"))
            cost_of_revenue = abs(raw_cogs) if raw_cogs is not None else None
            gross_profit = _to_float(is_row.get("isa5"))
            operating_income = _to_float(is_row.get("isa11"))

        net_income = _to_float(is_row.get("isa20"))
        eps = _to_float(is_row.get("isa23"))

        # Balance Sheet
        total_assets = _to_float(bs_row.get("bsa53"))
        total_liabilities = _to_float(bs_row.get("bsa54"))
        base_equity = _to_float(bs_row.get("bsa78"))
        minority_bank = _to_float(bs_row.get("bsa210")) or 0.0
        minority_pre15 = _to_float(bs_row.get("bsa95")) or 0.0

        # Under VAS banks & pre-2015 corporates, minority interest can sit outside bsa78
        stockholders_equity = base_equity
        if total_assets and total_liabilities is not None and base_equity is not None:
            extra_mi = minority_bank if abs(minority_bank) > 0 else minority_pre15
            if abs(extra_mi) > 0:
                diff_without = abs(total_assets - (total_liabilities + base_equity))
                diff_with = abs(total_assets - (total_liabilities + base_equity + extra_mi))
                if diff_with < diff_without:
                    stockholders_equity = base_equity + extra_mi

        cash_and_equivalents = _to_float(bs_row.get("bsa2"))
        short_term_debt = _to_float(bs_row.get("bsa56")) if not is_bank else None
        long_term_debt = _to_float(bs_row.get("bsa71")) if not is_bank else None

        # Cash Flow Statement
        operating_cash_flow = _to_float(cf_row.get("cfa18"))
        raw_capex = _to_float(cf_row.get("cfa19"))
        capex = abs(raw_capex) if raw_capex is not None else None
        free_cash_flow = (
            round(operating_cash_flow - capex, 2)
            if operating_cash_flow is not None and capex is not None
            else None
        )

        # Skip placeholder empty rows (all zeros)
        if not any(v not in (None, 0.0) for v in (revenue, net_income, total_assets)):
            continue

        results.append(
            {
                "fact_id": compute_fact_id(
                    "vietcap_vn30", company.ticker, period_type, end_dt, filed_dt, accn
                ),
                "source": "vietcap_vn30",
                "ticker": company.ticker,
                "company_name": company.company_name,
                "market": company.market,
                "entity_type": company.entity_type,
                "currency": company.currency,
                "accounting_standard": company.accounting_standard,
                "fiscal_year": yr,
                "fiscal_period": fp,
                "period_type": period_type,
                "fiscal_period_end": end_dt,
                "filed_date": filed_dt,
                "form_type": "VAS-ANNUAL" if period_type == "ANNUAL" else "VAS-QUARTERLY",
                "accession_number": accn,
                "is_restatement_filing": False,
                "revenue": revenue,
                "cost_of_revenue": cost_of_revenue,
                "gross_profit": gross_profit,
                "operating_income": operating_income,
                "net_income": net_income,
                "eps": eps,
                "total_assets": total_assets,
                "total_liabilities": total_liabilities,
                "stockholders_equity": stockholders_equity,
                "cash_and_equivalents": cash_and_equivalents,
                "short_term_debt": short_term_debt,
                "long_term_debt": long_term_debt,
                "operating_cash_flow": operating_cash_flow,
                "capex": capex,
                "free_cash_flow": free_cash_flow,
                "balance_sheet_diff_pct": None,
                "ingested_at_utc": ts_now,
                "batch_id": batch_id,
            }
        )

    return results


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True,
)
def _fetch_vietcap_section(ticker: str, section: str) -> dict[str, Any]:
    url = VIETCAP_FS_URL.format(ticker=ticker)
    with httpx.Client(headers=VIETCAP_HEADERS, timeout=20.0) as client:
        resp = client.get(url, params={"section": section})
        resp.raise_for_status()
        payload = resp.json()
        data = payload.get("data", {})
        return data if isinstance(data, dict) else {}


def collect_vietcap_company(
    company: MonitoredCompany,
    batch_id: str,
) -> tuple[list[BronzeFilingRecord], list[dict[str, Any]]]:
    """Fetch Income Statement, Balance Sheet & Cash Flow for one VN30 company."""
    now_utc = datetime.now(UTC)
    try:
        is_data = _fetch_vietcap_section(company.ticker, "INCOME_STATEMENT")
        bs_data = _fetch_vietcap_section(company.ticker, "BALANCE_SHEET")
        cf_data = _fetch_vietcap_section(company.ticker, "CASH_FLOW")
    except Exception as exc:
        logger.error("vietcap_fetch_failed", ticker=company.ticker, error=str(exc))
        return [], []

    facts = parse_vietcap_statements(
        company=company,
        income_data=is_data,
        balance_data=bs_data,
        cashflow_data=cf_data,
        batch_id=batch_id,
        now_utc=now_utc,
    )

    bronze_summary = {
        "ticker": company.ticker,
        "entity_type": company.entity_type,
        "years_count": len(is_data.get("years", [])),
        "quarters_count": len(is_data.get("quarters", [])),
        "extracted_rows": len(facts),
    }
    bronze_json = json.dumps(bronze_summary, separators=(",", ":"))
    bronze_id = hashlib.sha256(f"vietcap_vn30|{company.ticker}|{batch_id}".encode()).hexdigest()[
        :32
    ]
    bronze = [
        BronzeFilingRecord(
            bronze_id=bronze_id,
            source="vietcap_vn30",
            ticker=company.ticker,
            market="VN",
            section="VIETCAP_FS_SUMMARY",
            payload_json=bronze_json,
            ingested_at_utc=now_utc,
            batch_id=batch_id,
        )
    ]

    logger.info("vietcap_collected", ticker=company.ticker, rows=len(facts))
    return bronze, facts
