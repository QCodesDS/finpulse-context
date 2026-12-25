variable "project_name" {
  description = "Canonical project prefix for all AWS resources."
  type        = string
  default     = "finpulse-context"
}

variable "environment" {
  description = "Deployment environment (dev, prod)."
  type        = string
  default     = "prod"
}

variable "aws_region" {
  description = "AWS region (ap-southeast-1 Singapore for low latency to Vietnam)."
  type        = string
  default     = "ap-southeast-1"
}

variable "bucket_suffix" {
  description = "Globally unique lowercase suffix for S3 buckets."
  type        = string
  default     = "qcodesds-01"
}

variable "budget_alert_email" {
  description = "Email address for AWS Budgets FinOps guardrail notifications."
  type        = string
  default     = "alerts@example.com"
}

variable "monthly_budget_limit_usd" {
  description = "Hard monthly AWS budget cap in USD."
  type        = number
  default     = 5
}
