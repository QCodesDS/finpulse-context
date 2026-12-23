"""Live USD/VND exchange rate collector for cross-market financial normalization."""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
import structlog
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from ingestion.contracts import FxRateRecord

logger = structlog.get_logger(__name__)

FX_OPEN_API_URL = "https://open.er-api.com/v6/latest/USD"
FALLBACK_USD_VND_RATE = 25450.0


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=6),
    retry=retry_if_exception_type((httpx.RequestError, httpx.HTTPStatusError)),
    reraise=True,
)
def _fetch_fx_json() -> dict[str, object]:
    with httpx.Client(
        headers={"User-Agent": "FinPulseContext/0.1 (fx-collector)"},
        timeout=15.0,
    ) as client:
        resp = client.get(FX_OPEN_API_URL)
        resp.raise_for_status()
        data: dict[str, object] = resp.json()
        return data


def collect_usd_vnd_rate() -> FxRateRecord:
    """Fetch live USD/VND rate with resilient fallback so pipelines never halt on FX outage."""
    now_utc = datetime.now(UTC)
    try:
        payload = _fetch_fx_json()
        rates = payload.get("rates")
        if isinstance(rates, dict) and isinstance(rates.get("VND"), (int, float)):
            rate = float(rates["VND"])
            logger.info("fx_rate_collected", pair="USD/VND", rate=rate, source="open_er_api")
            return FxRateRecord(
                rate_date=now_utc.date(),
                rate=round(rate, 2),
                source="open_er_api",
                ingested_at_utc=now_utc,
            )
    except Exception as exc:
        logger.warning("fx_rate_fallback_used", error=str(exc), fallback=FALLBACK_USD_VND_RATE)

    return FxRateRecord(
        rate_date=now_utc.date(),
        rate=FALLBACK_USD_VND_RATE,
        source="fallback_reference",
        ingested_at_utc=now_utc,
    )
