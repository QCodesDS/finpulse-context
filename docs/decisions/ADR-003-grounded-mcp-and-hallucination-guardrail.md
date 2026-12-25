# ADR-003: Grounded MCP Server & Numerical Hallucination Guardrail

## Context
LLMs queried directly on financial data frequently fabricate numbers, mix fiscal years, or hallucinate ratios. Furthermore, embedding paid API keys in static frontend JavaScript creates severe security and billing risks.

## Decision
Implement a 3-layer **Zero-Hallucination AI Context Platform**:
1. **Model Context Protocol Server (`ai_context/mcp_server.py`):** Native JSON-RPC 2.0 over stdio (`uv run finpulse-mcp`) exposing 4 audited tools (`get_company_financials`, `compare_peers`, `audit_restatements`, `screen_financial_health`) with mandatory `accession_number` & `filed_date` citations.
2. **Batch Grounded Briefs + Numerical Hallucination Guardrail (`ai_context/guardrail.py`, `ai_context/briefs.py`):** Optional free-tier Gemini enrichment runs inside CI (key kept strictly in GitHub Secrets). Every numerical figure in candidate LLM text is verified against the company's audited `PeerCompanyRow` ground truth; any unverified number triggers an automatic fallback to a 100% deterministic audited brief.
3. **Producer–Consumer Schema Contract (`lakehouse/serving_schema.py`):** Strict Pydantic `DashboardPayloadContract` guarantees Gold Marts, MCP Server, and Web UI never drift out of sync.
