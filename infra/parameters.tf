# Reference names only. Never read or write credential values in Terraform.
variable "enable_callback_parameters" {
  type    = bool
  default = false
}
variable "enable_optional_whatsapp" {
  type    = bool
  default = false
}

data "aws_caller_identity" "current" {
  count = var.enable_callback_parameters ? 1 : 0
}
resource "aws_iam_role_policy" "callbacks" {
  count = var.enable_callback_parameters ? 1 : 0
  role  = aws_iam_role.fn["api"].id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["ssm:GetParameter"]
      Resource = [for name in(var.enable_optional_whatsapp ? ["meta-app", "meta-verify", "telegram-webhook"] : ["telegram-webhook"]) : "arn:aws:ssm:ap-south-1:${data.aws_caller_identity.current[0].account_id}:parameter/warningloop-drill/${name}"]
    }]
  })
}

# Provider callbacks authenticate raw bodies inside the handler. No public route by default.
resource "aws_apigatewayv2_route" "callback" {
  for_each  = var.enable_callback_parameters ? toset(concat(["POST /api/v1/webhooks/telegram"], var.enable_optional_whatsapp ? ["GET /api/v1/webhooks/whatsapp", "POST /api/v1/webhooks/whatsapp"] : [])) : toset([])
  api_id    = aws_apigatewayv2_api.api.id
  route_key = each.key
  target    = "integrations/${aws_apigatewayv2_integration.fn.id}"
}
