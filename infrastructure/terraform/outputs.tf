output "api_endpoint" {
  description = "API Gateway endpoint URL"
  value       = "${aws_apigatewayv2_api.analysis.api_endpoint}/prod/analyze"
}

output "frontend_url" {
  description = "S3 website URL for frontend"
  value       = aws_s3_bucket_website_configuration.frontend.website_endpoint
}

output "dynamodb_table_name" {
  description = "DynamoDB table name for cache"
  value       = aws_dynamodb_table.analysis_cache.name
}

output "lambda_function_arn" {
  description = "Lambda function ARN"
  value       = aws_lambda_function.analysis.arn
}
