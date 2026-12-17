terraform {
  required_version = "= 1.15.9"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.35.1"
    }
  }
}

variable "region" {
  type    = string
  default = "ap-south-1"
  validation {
    condition     = var.region == "ap-south-1"
    error_message = "WarningLoop requires Mumbai."
  }
}
provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "WarningLoop", Environment = "drill" }
  }
}

resource "aws_sqs_queue" "dead" {
  name                      = "warningloop-drill-dead"
  message_retention_seconds = 345600
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "events" {
  name                       = "warningloop-drill-events"
  message_retention_seconds  = 86400
  visibility_timeout_seconds = 180
  sqs_managed_sse_enabled    = true
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.dead.arn
    maxReceiveCount     = 3
  })
}

resource "aws_dynamodb_table" "drill" {
  name             = "warningloop-drill"
  stream_enabled   = true
  stream_view_type = "NEW_IMAGE"
  billing_mode     = "PAY_PER_REQUEST"
  hash_key         = "pk"
  range_key        = "sk"
  attribute {
    name = "pk"
    type = "S"
  }
  attribute {
    name = "sk"
    type = "S"
  }
  ttl {
    enabled        = true
    attribute_name = "expires"
  }
  server_side_encryption {
    enabled = true
  }
  on_demand_throughput {
    max_read_request_units  = 40
    max_write_request_units = 128
  }
}
