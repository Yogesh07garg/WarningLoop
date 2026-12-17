variable "image_uri" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}[.]dkr[.]ecr[.]ap-south-1[.]amazonaws[.]com/[a-z0-9_./-]+@sha256:[a-f0-9]{64}$", var.image_uri))
    error_message = "Use an immutable Mumbai ECR digest."
  }
}
variable "subjects" {
  type    = map(string)
  default = {}
  validation {
    condition     = length(distinct(values(var.subjects))) == length(var.subjects) && alltrue([for role in values(var.subjects) : contains(["coordinator", "household", "volunteer", "backup"], role)])
    error_message = "Bind each synthetic role to one distinct Cognito subject."
  }
}
locals {
  name      = "warningloop-drill"
  functions = toset(["api", "worker", "planner", "maintenance"])
  issuer    = "https://cognito-idp.${var.region}.amazonaws.com/${aws_cognito_user_pool.users.id}"
}
resource "aws_cognito_user_pool" "users" {
  name = local.name
  admin_create_user_config { allow_admin_create_user_only = true }
  password_policy {
    minimum_length    = 14
    require_lowercase = true
    require_uppercase = true
    require_numbers   = true
    require_symbols   = true
  }
}
resource "aws_cognito_user_pool_domain" "login" {
  domain       = "wl-${lower(replace(aws_cognito_user_pool.users.id, "_", "-"))}"
  user_pool_id = aws_cognito_user_pool.users.id
}
resource "aws_cognito_user_pool_client" "web" {
  name                                 = local.name
  user_pool_id                         = aws_cognito_user_pool.users.id
  generate_secret                      = false
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes                 = ["openid"]
  supported_identity_providers         = ["COGNITO"]
  callback_urls                        = ["https://${aws_cloudfront_distribution.web.domain_name}/"]
  logout_urls                          = ["https://${aws_cloudfront_distribution.web.domain_name}/"]
  prevent_user_existence_errors        = "ENABLED"
  enable_token_revocation              = true
}
resource "aws_cloudwatch_log_group" "function" {
  for_each          = local.functions
  name              = "/aws/lambda/${local.name}-${each.key}"
  retention_in_days = 3
}
resource "aws_iam_role" "fn" {
  for_each           = local.functions
  name               = "${local.name}-${each.key}"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "fn" {
  for_each = local.functions
  role     = aws_iam_role.fn[each.key].id
  policy = jsonencode({ Version = "2012-10-17", Statement = concat([
    { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "${aws_cloudwatch_log_group.function[each.key].arn}:*" },
    { Effect = "Allow", Action = each.key == "worker" ? ["dynamodb:PutItem", "dynamodb:UpdateItem"] : concat(["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:ConditionCheckItem"], each.key == "maintenance" ? ["dynamodb:Query", "dynamodb:DeleteItem", "dynamodb:UpdateItem"] : each.key == "api" ? ["dynamodb:UpdateItem"] : []), Resource = aws_dynamodb_table.drill.arn }
  ], contains(["worker", "planner"], each.key) ? [{ Effect = "Allow", Action = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"], Resource = each.key == "planner" ? aws_sqs_queue.planning.arn : aws_sqs_queue.events.arn }] : []) })
}
resource "aws_lambda_function" "fn" {
  for_each      = local.functions
  function_name = "${local.name}-${each.key}"
  role          = aws_iam_role.fn[each.key].arn
  package_type  = "Image"
  image_uri     = var.image_uri
  architectures = ["x86_64"]
  timeout       = each.key == "planner" ? 90 : 25
  memory_size   = 1024
  environment {
    variables = { SUPERVISED_START = tostring(var.supervised_start), SCHEDULED_SOURCE = each.key == "maintenance" && var.scheduled_source ? "on" : "off", CALLBACK_CONFIG = each.key == "api" && var.enable_callback_parameters ? "ssm" : "off", TABLE = aws_dynamodb_table.drill.name, ISSUER = local.issuer, CLIENT_ID = aws_cognito_user_pool_client.web.id, SUBJECTS = each.key == "api" ? jsonencode(var.subjects) : "{}", FUNCTION_KIND = each.key }
  }
  depends_on = [aws_iam_role_policy.fn]
}
resource "aws_lambda_event_source_mapping" "queue" {
  event_source_arn        = aws_sqs_queue.events.arn
  function_name           = aws_lambda_function.fn["worker"].arn
  batch_size              = 5
  function_response_types = ["ReportBatchItemFailures"]
  scaling_config { maximum_concurrency = 2 }
}
resource "aws_iam_role" "pipe" {
  name               = "${local.name}-pipe"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Service = "pipes.amazonaws.com" }, Action = "sts:AssumeRole" }] })
}
resource "aws_iam_role_policy" "pipe" {
  role = aws_iam_role.pipe.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["dynamodb:DescribeStream", "dynamodb:GetRecords", "dynamodb:GetShardIterator", "dynamodb:ListStreams"], Resource = aws_dynamodb_table.drill.stream_arn },
    { Effect = "Allow", Action = ["sqs:SendMessage"], Resource = [aws_sqs_queue.planning.arn, aws_sqs_queue.events.arn, aws_sqs_queue.dead.arn] }
  ] })
}
resource "aws_pipes_pipe" "audit" {
  name     = "${local.name}-audit"
  role_arn = aws_iam_role.pipe.arn
  source   = aws_dynamodb_table.drill.stream_arn
  target   = aws_sqs_queue.events.arn
  source_parameters {
    dynamodb_stream_parameters {
      starting_position             = "TRIM_HORIZON"
      batch_size                    = 1
      maximum_retry_attempts        = 3
      maximum_record_age_in_seconds = 3600
      dead_letter_config { arn = aws_sqs_queue.dead.arn }
    }
    filter_criteria {
      filter { pattern = jsonencode({ eventName = ["INSERT"], dynamodb = { Keys = { sk = { S = [{ prefix = "OP#" }] } } } }) }
    }
  }
  depends_on = [aws_iam_role_policy.pipe]
}
resource "aws_apigatewayv2_api" "api" {
  name          = local.name
  protocol_type = "HTTP"
  cors_configuration {
    max_age       = 300
    allow_origins = ["https://${aws_cloudfront_distribution.web.domain_name}"]
    allow_methods = ["GET", "POST", "DELETE", "OPTIONS"]
    allow_headers = ["authorization", "if-match", "idempotency-key", "content-type", "x-confirm", "x-inbox-tag"]
  }
}
resource "aws_apigatewayv2_authorizer" "jwt" {
  api_id           = aws_apigatewayv2_api.api.id
  name             = "drill-access"
  authorizer_type  = "JWT"
  identity_sources = ["$request.header.Authorization"]
  jwt_configuration {
    audience = [aws_cognito_user_pool_client.web.id]
    issuer   = local.issuer
  }
}
resource "aws_apigatewayv2_integration" "fn" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.fn["api"].invoke_arn
  payload_format_version = "2.0"
}
resource "aws_apigatewayv2_route" "api" {
  for_each           = toset(["GET /api/v1/subject", "DELETE /api/v1/subject", "POST /api/v1/alerts/import", "GET /api/v1/notifications", "POST /api/v1/notifications", "GET /api/v1/streets", "GET /api/v1/position", "POST /api/v1/position", "DELETE /api/v1/position", "POST /api/v1/jobs", "GET /api/v1/jobs/{job}", "POST /api/v1/jobs/{job}/cancel", "GET /api/v1/inbox", "POST /api/v1/drills/current/{action}"])
  api_id             = aws_apigatewayv2_api.api.id
  route_key          = each.key
  target             = "integrations/${aws_apigatewayv2_integration.fn.id}"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.jwt.id
}
resource "aws_lambda_permission" "invoke" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.fn["api"].function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.api.execution_arn}/*/*/api/v1/*"
}
resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true
  default_route_settings {
    throttling_burst_limit = 6
    throttling_rate_limit  = 3
  }
}
resource "aws_cloudwatch_metric_alarm" "dead" {
  alarm_name          = "${local.name}-dead"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  treat_missing_data  = "notBreaching"
  dimensions          = { QueueName = aws_sqs_queue.dead.name }
}
