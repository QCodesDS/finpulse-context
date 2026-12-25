# ADR-001: Accounting Data Contracts & Quarantine DLQ (US GAAP + VAS)

## Context
Financial statement APIs mix disparate taxonomies (US SEC XBRL vs Vietnam VAS), corporate vs bank reporting layouts, negative-signed expenses, and edge-case equity classifications. Silently ingesting corrupted or imbalanced filings into Gold Marts causes cascading errors in ratios and downstream AI outputs.

## Decision
Enforce strict Pydantic `FinancialStatementFact` **Accounting Data Contracts** at the Silver ingestion boundary (`ingestion/contracts.py`):
1. **Fundamental Accounting Equation:** `|Assets - (Liabilities + Equity)| / Assets <= 3.0%` (recording exact `balance_sheet_diff_pct` for audit SLA monitoring).
2. **Corporate Gross Profit Identity:** `|Gross Profit - (Revenue - COGS)| / Revenue <= 3.0%` (skipped cleanly for `entity_type == "BANK"`).
3. **Bitemporal Sanity:** `filed_date >= fiscal_period_end - 5 days`.
4. **XBRL Duration Filtering:** Annual flows require `330–385` days; quarterly flows require `75–105` days so embedded Q4 numbers inside 10-K filings never overwrite Full-Year revenue.
5. **Dead-Letter Queue (Quarantine):** Every violation is persisted idempotently into `finpulse.quarantine_accounting_errors` rather than silently dropped or halting the batch.

## Real-World Evidence
On live 20-company ingestion (10 US + 10 VN30), 19/20 companies achieved a 100% pass rate, while the contract automatically isolated 12 historical `TSLA` 2016–2018 filings where SolarCity *Mezzanine Equity / Redeemable Noncontrolling Interest* sat between Liabilities and Stockholders' Equity (~4.8% gap).
