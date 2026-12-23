# FinPulse Context — Multi-Market Financial Filings Lakehouse, Bitemporal Restatements & Grounded AI/MCP Platform

[![CI — Quality, Types, Contracts & Security](https://github.com/QCodesDS/finpulse-context/actions/workflows/ci.yml/badge.svg)](https://github.com/QCodesDS/finpulse-context/actions/workflows/ci.yml)

**FinPulse Context** is a **0-cost Dual-Mode AWS Data Engineering & AI Context Platform** unifying audited financial filings across **20 flagship public companies** (**10 US SEC EDGAR** + **10 Vietnam VN30**):

1. **Multi-Market Ingestion & Accounting Data Contracts:** US SEC EDGAR XBRL (`data.sec.gov`) + Vietnam VN30 (`Vietcap IQ Insight`) + Live USD/VND FX → Canonical Financial Schema → Pydantic **Accounting Equation Contracts** ($\text{Assets} \approx \text{Liabilities} + \text{Equity}$, $\text{Gross Profit} \approx \text{Revenue} - \text{COGS}$) → **Apache Iceberg v2** (Bronze / Silver / Quarantine DLQ).
2. **Bitemporal Lakehouse & SCD Type 2 Restatements (`dbt Core + DuckDB`):** Tracks both `fiscal_period_end` and `filed_date` to detect historical accounting restatements (`mart_restatement_audit`), cross-market currency normalization (USD & VND), financial health ratios, and peer comparisons.
3. **Grounded AI / MCP Server & Hallucination Guardrails:** Live Python **MCP Server** exposing audited Gold Marts with exact `SEC Accession Number` citations + Batch LLM Brief enrichment with Python numerical verification guardrails.
4. **Investor Web App & PWA + AWS Terraform FinOps (0 USD/mo):** Editorial minimal web app for everyday investors + `?view=tech` Engineering Inspector + modular AWS Terraform (`S3`, `Glue`, `Athena`, `CloudFront OAC`, `Lambda`, `AWS Budgets`).

> Developed strictly via **GitHub Flow**: `main` is protected with required CI (`ruff`, `mypy`, `pytest --cov`, secret guardrail); all work ships via feature branches and Pull Requests.
