# Reference names only. Never read or write credential values in Terraform.
variable "enable_callback_parameters" {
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
      Resource = [for name in ["meta-app", "meta-verify", "telegram-webhook"] : "arn:aws:ssm:ap-south-1:${data.aws_caller_identity.current[0].account_id}:parameter/warningloop-drill/${name}"]
    }]
  })
}
