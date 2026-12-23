"""Unit tests for SEC EDGAR XBRL & Vietcap VN30 multi-market collectors."""

from __future__ import annotations

from datetime import date

from ingestion.collectors.sec_edgar import parse_sec_company_facts
from ingestion.collectors.vietcap import parse_vietcap_statements
from ingestion.config import COMPANY_BY_TICKER
from ingestion.contracts import validate_and_split_filings


def test_sec_parser_separates_q4_from_fy_and_preserves_restatements() -> None:
    aapl = COMPANY_BY_TICKER["AAPL"]
    payload = {
        "cik": 320193,
        "entityName": "Apple Inc.",
        "facts": {
            "us-gaap": {
                "RevenueFromContractWithCustomerExcludingAssessedTax": {
                    "units": {
                        "USD": [
                            # 3-month Q4 embedded inside 10-K -> MUST NOT overwrite FY!
                            {
                                "start": "2022-06-26",
                                "end": "2022-09-24",
                                "val": 90_146_000_000,
                                "accn": "0000320193-22-000108",
                                "fy": 2022,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            },
                            # True 12-month FY2022 initial filing
                            {
                                "start": "2021-09-26",
                                "end": "2022-09-24",
                                "val": 394_328_000_000,
                                "accn": "0000320193-22-000108",
                                "fy": 2022,
                                "fp": "FY",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            },
                            # Comparative restated FY2022 reported in 10-K/A a year later
                            {
                                "start": "2021-09-26",
                                "end": "2022-09-24",
                                "val": 394_500_000_000,
                                "accn": "0000320193-23-000106",
                                "fy": 2023,
                                "fp": "FY",
                                "form": "10-K/A",
                                "filed": "2023-11-03",
                            },
                            # 6-month YTD flow -> should be skipped
                            {
                                "start": "2022-09-25",
                                "end": "2023-04-01",
                                "val": 212_000_000_000,
                                "accn": "0000320193-23-000064",
                                "fy": 2023,
                                "fp": "Q2",
                                "form": "10-Q",
                                "filed": "2023-05-05",
                            },
                        ]
                    }
                },
                "Assets": {
                    "units": {
                        "USD": [
                            {
                                "end": "2022-09-24",
                                "val": 352_755_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
                "LiabilitiesCurrent": {
                    "units": {
                        "USD": [
                            {
                                "end": "2022-09-24",
                                "val": 153_982_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
                "LiabilitiesNoncurrent": {
                    "units": {
                        "USD": [
                            {
                                "end": "2022-09-24",
                                "val": 148_101_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
                "StockholdersEquity": {
                    "units": {
                        "USD": [
                            {
                                "end": "2022-09-24",
                                "val": 50_672_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
                "NetCashProvidedByUsedInOperatingActivities": {
                    "units": {
                        "USD": [
                            {
                                "start": "2021-09-26",
                                "end": "2022-09-24",
                                "val": 122_151_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
                "PaymentsToAcquirePropertyPlantAndEquipment": {
                    "units": {
                        "USD": [
                            {
                                "start": "2021-09-26",
                                "end": "2022-09-24",
                                "val": 10_708_000_000,
                                "accn": "0000320193-22-000108",
                                "form": "10-K",
                                "filed": "2022-10-28",
                            }
                        ]
                    }
                },
            }
        },
    }

    rows = parse_sec_company_facts(aapl, payload, batch_id="test-sec")
    annual_rows = [r for r in rows if r["period_type"] == "ANNUAL"]
    quarterly_rows = [r for r in rows if r["period_type"] == "QUARTERLY"]

    # Both initial 10-K and restated 10-K/A for FY2022 are preserved separately!
    assert len(annual_rows) == 2
    assert annual_rows[0]["revenue"] == 394_328_000_000.0
    assert annual_rows[0]["total_liabilities"] == 153_982_000_000.0 + 148_101_000_000.0
    assert annual_rows[0]["free_cash_flow"] == 111_443_000_000.0
    assert annual_rows[1]["revenue"] == 394_500_000_000.0
    assert annual_rows[1]["is_restatement_filing"] is True

    # Embedded Q4 3-month flow landed cleanly in QUARTERLY without corrupting ANNUAL!
    assert len(quarterly_rows) == 1
    assert quarterly_rows[0]["revenue"] == 90_146_000_000.0

    valid, quarantined = validate_and_split_filings(rows, batch_id="test-sec")
    assert len(quarantined) == 0
    assert len(valid) == 3


def test_vietcap_corporate_and_bank_parsing() -> None:
    fpt = COMPANY_BY_TICKER["FPT"]
    fpt_is = {
        "years": [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "updateDate": "2025-03-20T10:00:00",
                "isa3": 62_849_000_000_000.0,
                "isa4": -39_149_000_000_000.0,
                "isa5": 23_700_000_000_000.0,
                "isa11": 11_070_000_000_000.0,
                "isa20": 9_427_000_000_000.0,
                "isa23": 5_350.0,
            }
        ],
        "quarters": [],
    }
    fpt_bs = {
        "years": [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "bsa53": 72_000_000_000_000.0,
                "bsa54": 36_200_000_000_000.0,
                "bsa78": 35_800_000_000_000.0,
                "bsa2": 9_300_000_000_000.0,
            }
        ],
        "quarters": [],
    }
    fpt_cf = {
        "years": [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "cfa18": 11_500_000_000_000.0,
                "cfa19": -3_200_000_000_000.0,
            }
        ],
        "quarters": [],
    }
    fpt_rows = parse_vietcap_statements(fpt, fpt_is, fpt_bs, fpt_cf, batch_id="test-vn")
    assert len(fpt_rows) == 1
    assert fpt_rows[0]["cost_of_revenue"] == 39_149_000_000_000.0
    assert fpt_rows[0]["free_cash_flow"] == 8_300_000_000_000.0
    assert fpt_rows[0]["filed_date"] == date(2025, 3, 20)

    vcb = COMPANY_BY_TICKER["VCB"]
    vcb_is = {
        "years": [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "updateDate": "2025-03-25T10:00:00",
                "isb38": 68_500_000_000_000.0,
                "isb40": 45_000_000_000_000.0,
                "isa20": 33_800_000_000_000.0,
                "isa23": 6_040.0,
            }
        ],
        "quarters": [],
    }
    vcb_bs = {
        "years": [
            {
                "yearReport": 2024,
                "lengthReport": 5,
                "bsa53": 2_085_000_000_000_000.0,
                "bsa54": 1_889_000_000_000_000.0,
                "bsa78": 195_800_000_000_000.0,
                "bsa210": 200_000_000_000.0,  # Minority interest reconciles exact Assets!
            }
        ],
        "quarters": [],
    }
    vcb_rows = parse_vietcap_statements(vcb, vcb_is, vcb_bs, {}, batch_id="test-vn")
    assert len(vcb_rows) == 1
    assert vcb_rows[0]["revenue"] == 68_500_000_000_000.0
    assert vcb_rows[0]["stockholders_equity"] == 196_000_000_000_000.0

    valid, quarantined = validate_and_split_filings(fpt_rows + vcb_rows, batch_id="test-vn")
    assert len(quarantined) == 0
    assert len(valid) == 2
