# ADR-004: Dual-Mode AWS FinOps IaC (0 USD Portfolio Runtime)

## Context
Always-on AWS compute (NAT Gateways, RDS, EC2 with public IPv4) costs $30–$100/month, which is unsustainable for a continuous portfolio platform.

## Decision
Adopt a **Dual-Mode Architecture** (`STORAGE_MODE=local | minio | aws`):
- **Live Portfolio Hosting (0 USD/mo):** GitHub Actions runs hourly/daily ingestion + Iceberg + dbt Core + Gold export and deploys static serving artifacts + PWA to GitHub Pages.
- **Production AWS IaC (`infra/terraform/`):** Complete modular Terraform validated in CI featuring private S3 buckets with 90-day Bronze lifecycle, Glue + Athena with a hard **1 GiB scan cutoff**, CloudFront OAC eliminating S3 egress charges, ARM64 Graviton2 Lambda for serverless MCP HTTPS endpoints, least-privilege IAM, and **AWS Budgets hard alerts at $2 / $5**.
