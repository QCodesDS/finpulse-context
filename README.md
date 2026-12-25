# FinPulse Context — Multi-Market Financial Lakehouse, Bitemporal Restatements & Grounded AI/MCP Platform

[![CI — Quality, Types, Contracts & Security](https://github.com/QCodesDS/finpulse-context/actions/workflows/ci.yml/badge.svg)](https://github.com/QCodesDS/finpulse-context/actions/workflows/ci.yml)
[![Build Gold Marts & Deploy Investor Web App](https://github.com/QCodesDS/finpulse-context/actions/workflows/deploy-dashboard.yml/badge.svg)](https://github.com/QCodesDS/finpulse-context/actions/workflows/deploy-dashboard.yml)

**Live Investor Web App & PWA (0 USD/mo):** https://qcodesds.github.io/finpulse-context/  
**Deep-Link Example (FPT):** https://qcodesds.github.io/finpulse-context/?ticker=FPT  
**Engineering & Recruiter Inspector:** https://qcodesds.github.io/finpulse-context/?view=tech

---

## Why FinPulse Context?

Everyday retail investors comparing **Vietnam VN30** leaders (VAS, VND) with **US Public Companies** (US GAAP, USD) face fragmented filings, currency mismatches, silent historical accounting restatements, and AI chatbots that hallucinate financial figures.

**FinPulse Context** solves this end-to-end as a **0 USD/month Dual-Mode AWS Lakehouse & AI Context Platform**:

- **Multi-Market Ingestion & Accounting Data Contracts:** Unifies official **US SEC EDGAR XBRL** (`data.sec.gov`, 10 US flagships), **Vietnam VN30** (`Vietcap IQ Insight`, 10 VN leaders), and **live USD/VND FX** (`open.er-api.com`). Every filing is validated by Pydantic **Accounting Equation Contracts** (`Assets ≈ Liabilities + Equity` within 3%, Corporate `Gross Profit ≈ Revenue - COGS` within 3%, filing date monotonicity, strict annual/quarterly duration checks) before landing in **Apache Iceberg v2**. Failing filings are routed transparently to an **Iceberg Quarantine Dead-Letter Queue (DLQ)**.
- **Bitemporal Restatement Audit & SCD Type 2 (`dbt Core + DuckDB`):** Retains *every* historical filed version keyed by `(ticker, fiscal_period_end, filed_date, accession_number)`. Uses per-metric `arg_max` comparative preservation to build authoritative Gold Marts and automatically detects **As-Reported vs. As-Restated** accounting revisions (`mart_restatement_audit`), bank-calibrated Financial Health Scores (0–100), and cross-market USD/VND peer comparisons.
- **Grounded MCP Server & Numerical Hallucination Guardrail:** Ships a native **Model Context Protocol (MCP 2024-11-05)** server (`uv run finpulse-mcp` / AWS Lambda ARM64) exposing 4 audited financial tools with exact filing citations, paired with a Python **Numerical Hallucination Guardrail** that verifies every numeric claim in LLM-generated briefs against Gold truth before export.
- **Editorial Investor Web App & PWA + AWS FinOps IaC:** Apple Stocks × Koyfin minimal UI (Vietnamese & English, Light & Dark mode, offline-capable PWA, Watchlist, Cross-Market Comparator, Grounded Copilot with optional BYOK Gemini, and `?view=tech` Engineering Inspector) plus modular **AWS Terraform** (`S3`, `Glue`, `Athena`, `CloudFront OAC`, `Lambda ARM64`, `IAM`, `AWS Budgets` \$2/\$5 alerts).

---

## End-to-End Architecture

```mermaid
flowchart LR
    subgraph Sources["Official Public APIs (0 USD)"]
        SEC["US SEC EDGAR XBRL<br/>(10 US GAAP · USD)"]
        VN["Vietcap IQ Insight<br/>(10 VN30 VAS · VND)"]
        FX["Live USD/VND FX<br/>(open.er-api.com)"]
    end

    subgraph Contracts["Pydantic Accounting Contracts"]
        VAL["Assets ≈ Liab + Equity<br/>GP ≈ Rev - COGS<br/>Duration & Date Guards"]
    end

    subgraph Lakehouse["Apache Iceberg v2 (Local / S3 + Glue)"]
        BRZ["bronze_filings_raw"]
        SLV["silver_financial_facts<br/>(Bitemporal Versions)"]
        DLQ["quarantine_accounting_errors<br/>(DLQ)"]
        FXT["fx_rates_daily"]
    end

    subgraph Transform["dbt Core + DuckDB (47/47 Pass)"]
        SCD["SCD Type 2 Snapshot<br/>(snap_dim_company)"]
        FCT["fct_financial_statements<br/>(Per-metric arg_max)"]
        REST["mart_restatement_audit<br/>(As-Reported vs As-Restated)"]
        PEER["mart_peer_comparison<br/>& mart_financial_ratios"]
        SLA["mart_accounting_dq_sla"]
    end

    subgraph Serving["Grounded AI, MCP & Zero-Cost Serving"]
        GRD["Hallucination Guardrail<br/>& Bilingual Briefs"]
        MCP["MCP Server (JSON-RPC 2.0)<br/>4 Audited Tools + Lambda"]
        WEB["GitHub Pages / CloudFront<br/>Investor PWA + ?view=tech"]
    end

    SEC --> VAL
    VN --> VAL
    FX --> FXT
    VAL --> BRZ
    VAL -->|Valid| SLV
    VAL -->|Contract Breach| DLQ
    SLV --> SCD
    SLV --> FCT
    SLV --> REST
    FCT --> PEER
    FXT --> PEER
    SLV --> SLA
    DLQ --> SLA
    PEER --> GRD
    GRD --> WEB
    PEER --> MCP
    REST --> MCP
```

---

## Live Verified Metrics (20 Companies)

| Metric | Verified Result |
| :--- | :--- |
| **Coverage** | **20 flagship companies** — 10 US (`AAPL`, `MSFT`, `NVDA`, `GOOGL`, `AMZN`, `META`, `TSLA`, `COST`, `V`, `JPM`) + 10 VN30 (`FPT`, `HPG`, `VNM`, `MWG`, `VIC`, `VHM`, `GAS`, `VCB`, `TCB`, `MBB`) |
| **Accounting Contract Pass Rate** | **99.1%** (1,772 clean bitemporal Silver filings; automatically quarantined **12 authentic `TSLA` 2016–2018 SolarCity mezzanine-equity filings** with ~4.8% Balance Sheet gap + synthetic probes) |
| **Bitemporal Restatements Detected** | **96 real SEC EDGAR historical restatements** (33 `MATERIAL` >= 5% delta) |
| **dbt Core Build & Data Tests** | **47/47 passed** (3 staging views, 1 SCD Type 2 snapshot, 6 Gold Marts, 37 automated dbt tests) |
| **CI Quality Gates (`main` protected)** | `ruff` lint/format, `mypy` strict type check, `node --check` JS/PWA syntax, `pytest --cov` (80%+ coverage incl. UI DOM/i18n/Contract smoke tests), `terraform fmt/validate`, secret guardrail |
| **Running Cost** | **\$0 / month** on GitHub Actions + GitHub Pages (AWS Terraform FinOps stays within Free Tier with \$2/\$5 AWS Budgets guardrails) |

---

## Quickstart (Local 0-Cost Mode)

### Prerequisites
- Python **3.11** or **3.12** (`dbt-core 1.9` requires `<3.13`)
- [`uv`](https://docs.astral.sh/uv/) package manager
- Optional: `GEMINI_API_KEY` in `.env` for live Gemini 2.0 Flash narrative briefs (falls back automatically to 0-USD deterministic audited briefs)

### 1. Install & Build End-to-End Pipeline

```bash
git clone https://github.com/QCodesDS/finpulse-context.git
cd finpulse-context
cp .env.example .env

uv sync --extra dev

# Run full ingestion -> Iceberg v2 -> dbt Core + DuckDB -> Guardrail -> Gold Parquet & JSON
uv run finpulse-build --inject-anomalies
```

### 2. Preview the Investor Web App Locally

```bash
python -m http.server 8080 --directory dashboard
# Investor App:        http://localhost:8080/
# Deep-link (FPT):     http://localhost:8080/?ticker=FPT
# Engineering View:    http://localhost:8080/?view=tech
```

### 3. Run the Audited MCP Server (Claude Desktop / Cursor / Antigravity)

```bash
uv run finpulse-mcp
```

Example MCP client config (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "finpulse-context": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/finpulse-context", "finpulse-mcp"]
    }
  }
}
```

**Exposed MCP Tools (JSON-RPC 2.0, `2024-11-05`):**
1. `get_company_financials(ticker, period_type="ANNUAL", limit=5)` — Latest ratios, health score, multi-period trend & exact accession citation.
2. `compare_peers(tickers=["FPT", "MSFT"])` — Cross-market USD-normalized side-by-side comparison using live FX.
3. `audit_restatements(ticker="", severity="", limit=15)` — Bitemporal As-Reported vs. As-Restated accounting delta audit.
4. `screen_financial_health(market="ALL", min_health_score=70, min_roe_pct=15.0, limit=10)` — Screener across all 20 US + VN30 companies.

### 4. Run Full Local CI Suite

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy ingestion lakehouse ai_context
node --check dashboard/app.js && node --check dashboard/sw.js
uv run pytest -v --cov=ingestion --cov=lakehouse --cov=ai_context --cov-report=term-missing
```

---

## Architecture Decision Records (ADRs)

- [ADR-001: Pydantic Accounting Data Contracts & Quarantine DLQ](docs/decisions/ADR-001-accounting-contracts-and-quarantine.md)
- [ADR-002: Bitemporal Apache Iceberg v2 & Automated Restatement Detection](docs/decisions/ADR-002-bitemporal-iceberg-and-restatements.md)
- [ADR-003: Grounded MCP Server & Python Numerical Hallucination Guardrail](docs/decisions/ADR-003-grounded-mcp-and-hallucination-guardrail.md)
- [ADR-004: Zero-Cost Dual-Mode AWS Lakehouse & Terraform FinOps](docs/decisions/ADR-004-aws-finops-zero-cost-dual-mode.md)

---

## Workflow & Engineering Standards

Developed strictly via **GitHub Flow** with Branch Protection enforced on `main` (`test` + `terraform-validate` required checks, `enforce_admins: true`, `delete_branch_on_merge: true`), pre-commit hooks, Dependabot weekly dependency PRs, and Producer–Consumer Pydantic Schema Contracts guarding every downstream artifact.
