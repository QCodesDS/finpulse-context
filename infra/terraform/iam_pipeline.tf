data "aws_iam_policy_document" "pipeline_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "mcp_lambda" {
  name               = "${var.project_name}-mcp-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.pipeline_assume.json
}

data "aws_iam_policy_document" "mcp_least_privilege" {
  statement {
    sid     = "ReadOnlyGoldLakehouse"
    actions = ["s3:GetObject", "s3:ListBucket"]
    resources = [
      aws_s3_bucket.lakehouse.arn,
      "${aws_s3_bucket.lakehouse.arn}/iceberg/*",
      aws_s3_bucket.dashboard.arn,
      "${aws_s3_bucket.dashboard.arn}/data/*",
    ]
  }

  statement {
    sid       = "GlueCatalogReadOnly"
    actions   = ["glue:GetDatabase", "glue:GetTable", "glue:GetTables"]
    resources = ["*"]
  }

  statement {
    sid       = "BasicLambdaLogs"
    actions   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
    resources = ["arn:aws:logs:${var.aws_region}:*:log-group:/aws/lambda/${var.project_name}-*"]
  }
}

resource "aws_iam_role_policy" "mcp_least_privilege" {
  name   = "${var.project_name}-mcp-least-privilege"
  role   = aws_iam_role.mcp_lambda.id
  policy = data.aws_iam_policy_document.mcp_least_privilege.json
}
