resource "aws_pipes_pipe" "planning" {
  name     = "${local.name}-planning"
  role_arn = aws_iam_role.pipe.arn
  source   = aws_dynamodb_table.drill.stream_arn
  target   = aws_sqs_queue.planning.arn
  source_parameters {
    dynamodb_stream_parameters {
      starting_position             = "TRIM_HORIZON"
      batch_size                    = 1
      maximum_retry_attempts        = 3
      maximum_record_age_in_seconds = 3600
      dead_letter_config { arn = aws_sqs_queue.dead.arn }
    }
    filter_criteria {
      filter { pattern = jsonencode({ eventName = ["INSERT", "MODIFY"], dynamodb = { Keys = { sk = { S = [{ prefix = "JOB#" }] } }, NewImage = { phase = { S = ["queued"] } } } }) }
    }
  }
  depends_on = [aws_iam_role_policy.pipe]
}

resource "aws_sqs_queue" "planning" {
  name                       = "warningloop-drill-planning"
  message_retention_seconds  = 86400
  visibility_timeout_seconds = 540
  sqs_managed_sse_enabled    = true
  redrive_policy             = jsonencode({ deadLetterTargetArn = aws_sqs_queue.dead.arn, maxReceiveCount = 3 })
}
resource "aws_lambda_event_source_mapping" "planning" {
  event_source_arn        = aws_sqs_queue.planning.arn
  function_name           = aws_lambda_function.fn["planner"].arn
  batch_size              = 1
  function_response_types = ["ReportBatchItemFailures"]
  scaling_config { maximum_concurrency = 2 }
}
