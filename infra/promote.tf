resource "aws_iam_role" "promoter" {
  count = var.github == null ? 0 : 1
  name  = "${local.name}-promoter"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Principal = { Federated = var.github.oidc_provider_arn }, Action = "sts:AssumeRoleWithWebIdentity", Condition = { StringEquals = {
    "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
    "token.actions.githubusercontent.com:sub" = "repo:${var.github.repository}:environment:drill-backend"
  } } }] })
}
resource "aws_iam_role_policy" "promote" {
  count = var.github == null ? 0 : 1
  role  = aws_iam_role.promoter[0].id
  policy = jsonencode({ Version = "2012-10-17", Statement = [
    { Effect = "Allow", Action = ["lambda:GetFunction", "lambda:GetFunctionConfiguration", "lambda:UpdateFunctionCode"], Resource = [for fn in aws_lambda_function.fn : fn.arn] },
    { Effect = "Allow", Action = ["lambda:InvokeFunction"], Resource = aws_lambda_function.fn["api"].arn }
  ] })
}
