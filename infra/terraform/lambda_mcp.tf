data "archive_file" "mcp_lambda_zip" {
  type        = "zip"
  output_path = "${path.module}/.build/mcp_lambda.zip"

  source {
    content  = file("${path.module}/../../ai_context/lambda_handler.py")
    filename = "lambda_handler.py"
  }
}

resource "aws_lambda_function" "mcp_api" {
  function_name    = "${var.project_name}-mcp-api"
  role             = aws_iam_role.mcp_lambda.arn
  runtime          = "python3.11"
  architectures    = ["arm64"] # Graviton2: 20% lower cost & faster cold start
  handler          = "lambda_handler.lambda_handler"
  filename         = data.archive_file.mcp_lambda_zip.output_path
  source_code_hash = data.archive_file.mcp_lambda_zip.output_base64sha256
  memory_size      = 256
  timeout          = 15

  environment {
    variables = {
      STORAGE_MODE = "aws"
      S3_BUCKET    = aws_s3_bucket.lakehouse.bucket
      S3_REGION    = var.aws_region
    }
  }
}

resource "aws_lambda_function_url" "mcp_api" {
  function_name      = aws_lambda_function.mcp_api.function_name
  authorization_type = "NONE"

  cors {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST"]
    allow_headers = ["content-type"]
  }
}
