# FinPulse Context — AWS Terraform FinOps Stack (0–5 USD/mo Guardrailed)

## Architecture & Cost Guardrails
- **S3 Lakehouse (`s3_lakehouse.tf`):** Private Iceberg v2 warehouse with `block_public_acls`, AES256 encryption, and 90-day Bronze lifecycle expiration.
- **Glue + Athena (`glue_athena.tf`):** Serverless Iceberg SQL catalog with a hard **1 GiB (`1,073,741,824` bytes) scan cutoff** per query.
- **CloudFront OAC (`cloudfront_finops.tf`):** Eliminates S3 `$0.09/GB` direct egress using CloudFront Free Tier (1 TB/mo free) + private Origin Access Control.
- **Lambda ARM64 (`lambda_mcp.tf`):** Graviton2 serverless HTTPS endpoint for grounded MCP tools (1M requests/mo always free).
- **AWS Budgets (`budgets.tf`):** Hard alerts at **40% ($2)** and **100% ($5)**.

## Usage
```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
terraform apply
# Tear down completely with zero leftover charges:
terraform destroy
```
