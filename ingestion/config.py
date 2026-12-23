"""Configuration and 20-company multi-market registry (10 US SEC EDGAR + 10 Vietnam VN30)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

Market = Literal["US", "VN"]
Currency = Literal["USD", "VND"]
AccountingStandard = Literal["US_GAAP", "VAS"]
EntityType = Literal["CORPORATE", "BANK"]


@dataclass(frozen=True)
class MonitoredCompany:
    ticker: str
    company_name: str
    company_name_vi: str
    market: Market
    exchange: str
    sector: str
    sector_vi: str
    entity_type: EntityType
    currency: Currency
    accounting_standard: AccountingStandard
    sec_cik: str | None = None  # 10-digit zero-padded CIK for US SEC EDGAR


MONITORED_COMPANIES: tuple[MonitoredCompany, ...] = (
    # --- 10 US Flagship Public Companies (SEC EDGAR XBRL · US GAAP · USD) ---
    MonitoredCompany(
        ticker="AAPL",
        company_name="Apple Inc.",
        company_name_vi="Apple Inc.",
        market="US",
        exchange="NASDAQ",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0000320193",
    ),
    MonitoredCompany(
        ticker="MSFT",
        company_name="Microsoft Corporation",
        company_name_vi="Microsoft Corp.",
        market="US",
        exchange="NASDAQ",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0000789019",
    ),
    MonitoredCompany(
        ticker="NVDA",
        company_name="NVIDIA Corporation",
        company_name_vi="NVIDIA Corp.",
        market="US",
        exchange="NASDAQ",
        sector="Semiconductors",
        sector_vi="Bán dẫn & AI",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001045810",
    ),
    MonitoredCompany(
        ticker="GOOGL",
        company_name="Alphabet Inc.",
        company_name_vi="Alphabet (Google)",
        market="US",
        exchange="NASDAQ",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001652044",
    ),
    MonitoredCompany(
        ticker="AMZN",
        company_name="Amazon.com, Inc.",
        company_name_vi="Amazon.com",
        market="US",
        exchange="NASDAQ",
        sector="Consumer & Cloud",
        sector_vi="Thương mại & Cloud",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001018724",
    ),
    MonitoredCompany(
        ticker="META",
        company_name="Meta Platforms, Inc.",
        company_name_vi="Meta Platforms",
        market="US",
        exchange="NASDAQ",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001326801",
    ),
    MonitoredCompany(
        ticker="TSLA",
        company_name="Tesla, Inc.",
        company_name_vi="Tesla Inc.",
        market="US",
        exchange="NASDAQ",
        sector="Automotive & Energy",
        sector_vi="Xe điện & Năng lượng",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001318605",
    ),
    MonitoredCompany(
        ticker="COST",
        company_name="Costco Wholesale Corp.",
        company_name_vi="Costco Wholesale",
        market="US",
        exchange="NASDAQ",
        sector="Retail",
        sector_vi="Bán lẻ",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0000909832",
    ),
    MonitoredCompany(
        ticker="V",
        company_name="Visa Inc.",
        company_name_vi="Visa Inc.",
        market="US",
        exchange="NYSE",
        sector="FinTech & Payments",
        sector_vi="Tài chính & Thanh toán",
        entity_type="CORPORATE",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0001403161",
    ),
    MonitoredCompany(
        ticker="JPM",
        company_name="JPMorgan Chase & Co.",
        company_name_vi="JPMorgan Chase",
        market="US",
        exchange="NYSE",
        sector="Banking",
        sector_vi="Ngân hàng",
        entity_type="BANK",
        currency="USD",
        accounting_standard="US_GAAP",
        sec_cik="0000019617",
    ),
    # --- 10 Vietnam VN30 Leaders (Vietcap IQ Insight · VAS · VND) ---
    MonitoredCompany(
        ticker="FPT",
        company_name="FPT Corporation",
        company_name_vi="Tập đoàn FPT",
        market="VN",
        exchange="HOSE",
        sector="Technology",
        sector_vi="Công nghệ",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="HPG",
        company_name="Hoa Phat Group",
        company_name_vi="Tập đoàn Hòa Phát",
        market="VN",
        exchange="HOSE",
        sector="Materials",
        sector_vi="Thép & Vật liệu",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="VNM",
        company_name="Vietnam Dairy Products (Vinamilk)",
        company_name_vi="Sữa Việt Nam (Vinamilk)",
        market="VN",
        exchange="HOSE",
        sector="Consumer Staples",
        sector_vi="Tiêu dùng thiết yếu",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="MWG",
        company_name="Mobile World Investment Corp.",
        company_name_vi="Thế Giới Di Động",
        market="VN",
        exchange="HOSE",
        sector="Retail",
        sector_vi="Bán lẻ",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="VIC",
        company_name="Vingroup Joint Stock Company",
        company_name_vi="Tập đoàn Vingroup",
        market="VN",
        exchange="HOSE",
        sector="Conglomerate",
        sector_vi="Đa ngành",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="VHM",
        company_name="Vinhomes Joint Stock Company",
        company_name_vi="Vinhomes",
        market="VN",
        exchange="HOSE",
        sector="Real Estate",
        sector_vi="Bất động sản",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="GAS",
        company_name="PetroVietnam Gas JSC",
        company_name_vi="Tổng Công ty Khí Việt Nam (PV Gas)",
        market="VN",
        exchange="HOSE",
        sector="Energy",
        sector_vi="Năng lượng & Dầu khí",
        entity_type="CORPORATE",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="VCB",
        company_name="Vietcombank",
        company_name_vi="Ngân hàng Vietcombank",
        market="VN",
        exchange="HOSE",
        sector="Banking",
        sector_vi="Ngân hàng",
        entity_type="BANK",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="TCB",
        company_name="Techcombank",
        company_name_vi="Ngân hàng Techcombank",
        market="VN",
        exchange="HOSE",
        sector="Banking",
        sector_vi="Ngân hàng",
        entity_type="BANK",
        currency="VND",
        accounting_standard="VAS",
    ),
    MonitoredCompany(
        ticker="MBB",
        company_name="Military Commercial Joint Stock Bank",
        company_name_vi="Ngân hàng Quân Đội (MB Bank)",
        market="VN",
        exchange="HOSE",
        sector="Banking",
        sector_vi="Ngân hàng",
        entity_type="BANK",
        currency="VND",
        accounting_standard="VAS",
    ),
)

COMPANY_BY_TICKER: dict[str, MonitoredCompany] = {c.ticker: c for c in MONITORED_COMPANIES}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    finpulse_env: str = "dev"
    storage_mode: Literal["local", "minio", "aws"] = "local"
    local_warehouse_dir: str = "data/warehouse"

    sec_user_agent: str = "FinPulseContext/0.1 (vanquoc.datasci@gmail.com)"
    gemini_api_key: str = ""

    s3_bucket: str = "finpulse-lakehouse"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_region: str = "ap-southeast-1"

    @property
    def warehouse_path(self) -> Path:
        return Path(self.local_warehouse_dir).resolve()


def get_settings() -> Settings:
    return Settings()
