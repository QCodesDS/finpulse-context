# ADR-002: Bitemporal Iceberg Storage & Per-Metric `arg_max` Restatement Auditing

## Context
Public companies frequently restate prior-period financial figures in amended (`10-K/A`) or subsequent comparative `10-K` filings. Additionally, SEC `10-K` filings include 3 years of Income Statements/Cash Flows but only 2 years of Balance Sheets — naive `row_number() = 1` deduplication by `filed_date DESC` wipes out Year-3 Balance Sheet assets/equity with NULLs.

## Decision
1. **Bitemporal Primary Key:** `fact_id = SHA-256(source|ticker|period_type|fiscal_period_end|filed_date|accession_number)` preserves every historical filing version in Apache Iceberg v2 Silver.
2. **Per-Metric Latest Non-Null Authoritative View (`fct_financial_statements`):** Uses DuckDB `arg_max(metric, (filed_date, accession_number)) FILTER (WHERE metric IS NOT NULL)` so every statement line gets its latest restated value without ever wiping out Balance Sheet columns.
3. **Bitemporal Audit Mart (`mart_restatement_audit`):** Unpivots core metrics (`revenue`, `net_income`, `total_assets`, `stockholders_equity`, `operating_cash_flow`), compares earliest `as_reported` vs latest `as_restated`, and flags revisions `>= 0.1%` (`MINOR` / `MODERATE` / `MATERIAL >= 5%`).

## Consequences
Detected **96 authentic SEC EDGAR restatements (33 MATERIAL)** across our live 10 US flagship companies while maintaining 100% populated Balance Sheets across all historical fiscal years.
