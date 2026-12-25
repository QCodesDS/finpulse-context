resource "aws_glue_catalog_database" "finpulse" {
  name        = "finpulse_context"
  description = "Apache Iceberg v2 catalog for multi-market SEC EDGAR & VN30 financial filings."
}

resource "aws_athena_workgroup" "finpulse" {
  name          = "${var.project_name}-workgroup"
  description   = "FinOps-guarded Athena workgroup with 1 GiB per-query scan ceiling."
  force_destroy = true

  configuration {
    enforce_workgroup_configuration    = true
    bytes_scanned_cutoff_per_query     = 1073741824 # 1 GiB hard scan guardrail
    publish_cloudwatch_metrics_enabled = false

    result_configuration {
      output_location = "s3://${aws_s3_bucket.lakehouse.bucket}/athena-results/"

      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }
}
