variable "supervised_start" {
  type        = number
  default     = 0
  description = "Approved UTC epoch seconds. Zero keeps the timer disabled."
  validation {
    condition     = var.supervised_start >= 0 && floor(var.supervised_start) == var.supervised_start
    error_message = "Use whole UTC seconds."
  }
}
variable "scheduled_source" {
  type    = bool
  default = false
}
resource "aws_cloudwatch_event_rule" "maintenance" {
  name                = "${local.name}-maintenance"
  schedule_expression = "rate(2 minutes)"
  state               = var.supervised_start > 0 ? "ENABLED" : "DISABLED"
}
resource "aws_cloudwatch_event_target" "maintenance" {
  rule  = aws_cloudwatch_event_rule.maintenance.name
  arn   = aws_lambda_function.fn["maintenance"].arn
  input = jsonencode({ task = "maintenance-v1" })
  retry_policy {
    maximum_event_age_in_seconds = 60
    maximum_retry_attempts       = 0
  }
}
resource "aws_lambda_permission" "maintenance" {
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.fn["maintenance"].function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.maintenance.arn
}
resource "aws_lambda_function_event_invoke_config" "maintenance" {
  function_name                = aws_lambda_function.fn["maintenance"].function_name
  maximum_retry_attempts       = 0
  maximum_event_age_in_seconds = 60
}
resource "aws_cloudwatch_metric_alarm" "pressure" {
  for_each            = { ConcurrentExecutions = 8, Throttles = 1 }
  alarm_name          = "${local.name}-${each.key}"
  namespace           = "AWS/Lambda"
  metric_name         = each.key
  statistic           = each.key == "Throttles" ? "Sum" : "Maximum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = each.value
  treat_missing_data  = "notBreaching"
}
