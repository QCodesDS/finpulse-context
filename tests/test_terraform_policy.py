"""Policy-as-Code verification tests for AWS Terraform Security & FinOps guardrails."""

from __future__ import annotations

from pathlib import Path

TF_DIR = Path(__file__).resolve().parent.parent / "infra" / "terraform"


def _read_all_tf() -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in sorted(TF_DIR.glob("*.tf")))


def test_terraform_security_and_finops_guardrails() -> None:
    hcl = _read_all_tf()
    # Security: private S3 buckets + CloudFront Origin Access Control + SSE
    assert "aws_s3_bucket_public_access_block" in hcl
    assert "block_public_acls       = true" in hcl
    assert "aws_cloudfront_origin_access_control" in hcl
    assert 'sse_algorithm = "AES256"' in hcl
    # FinOps: 90-day Bronze lifecycle, 1 GiB Athena cutoff, ARM64 Lambda, AWS Budgets
    assert "days = 90" in hcl
    assert "bytes_scanned_cutoff_per_query     = 1073741824" in hcl
    assert 'architectures    = ["arm64"]' in hcl
    assert "aws_budgets_budget" in hcl
    # Zero hardcoded AWS keys
    assert "AKIA" not in hcl
