output "lakehouse_bucket" {
  value = aws_s3_bucket.lakehouse.bucket
}

output "cloudfront_dashboard_url" {
  value = "https://${aws_cloudfront_distribution.dashboard.domain_name}"
}

output "mcp_lambda_url" {
  value = aws_lambda_function_url.mcp_api.function_url
}

output "athena_workgroup" {
  value = aws_athena_workgroup.finpulse.name
}
