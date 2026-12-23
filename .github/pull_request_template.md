## Mini-Spec & Summary
<!-- What does this PR change, and what is the input -> contract -> output? -->
-

## Type of Change
- [ ] `feat` — New pipeline, dbt mart, MCP tool, or UI feature
- [ ] `fix` — Bug fix or accounting contract adjustment
- [ ] `docs` — Architecture docs, README, or ADR
- [ ] `chore` — CI/CD, Terraform, or dependency update

## Production Verification Checklist
- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass
- [ ] `uv run mypy ingestion lakehouse ai_context` passes with 0 type errors
- [ ] `uv run pytest --cov` passes (including Accounting Data Contracts & Bitemporal tests)
- [ ] Schema contract verified between Gold Marts, Web UI & MCP Server
- [ ] Zero secrets (`.env`, API keys) or local warehouse files committed
