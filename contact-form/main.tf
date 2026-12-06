
# Identify the AWS account
data "aws_caller_identity" "current" {}

# --------------------------------------------------
# 1. Lambda execution role
# --------------------------------------------------

resource "aws_iam_role" "lambda_execution" {
    name = "${local.prefix}lambda-execution-role"

    assume_role_policy = jsonencode({
        Version = "2012-10-17"
        Statement = [
        {
            Effect = "Allow"
            Principal = {
                Service = "lambda.amazonaws.com"
            }
            Action = "sts:AssumeRole"
        }
        ]
    })
}

# --------------------------------------------------
# 2. CloudWatch Log Group
# --------------------------------------------------

resource "aws_cloudwatch_log_group" "lambda" {
    name = "/aws/lambda/${local.prefix}handler"

    retention_in_days = var.log_retention_days
}

# --------------------------------------------------
# 3. Lambda execution role permissions
# --------------------------------------------------

resource "aws_iam_role_policy" "lambda_execution" {
    name = "${local.prefix}lambda-execution-policy"
    role = aws_iam_role.lambda_execution.id

    policy = jsonencode({
        Version = "2012-10-17"
        Statement = [
        {
            Sid = "SendContactFormEmail"
            Effect = "Allow"
            Action = [
            "ses:SendEmail"
            ]
            Resource = "arn:aws:ses:${var.aws_region}:${data.aws_caller_identity.current.account_id}:identity/bisankadry.link"

            Condition = {
            StringEquals = {
                "ses:FromAddress" = var.ses_sender_email
            }
            }
        },
        {
            Sid = "WriteLambdaLogs"
            Effect = "Allow"
            Action = [
            "logs:CreateLogStream",
            "logs:PutLogEvents"
            ]
            Resource = "${aws_cloudwatch_log_group.lambda.arn}:*"
        }
        ]
    })
}

# --------------------------------------------------
# 4. Lambda function
# --------------------------------------------------

resource "aws_lambda_function" "handler" {
    function_name = "${local.prefix}handler"

    role = aws_iam_role.lambda_execution.arn
    runtime = var.lambda_runtime
    handler = "lambda_function.lambda_handler"

    filename = "${path.module}/lambda/lambda.zip"
    source_code_hash = filebase64sha256("${path.module}/lambda/lambda.zip")

    timeout = 10
    memory_size = 128

    environment {
        variables = {
        SENDER_EMAIL = var.ses_sender_email
        RECIPIENT_EMAIL = var.ses_recipient_email
        }
    }

    depends_on = [
        aws_iam_role_policy.lambda_execution,
        aws_cloudwatch_log_group.lambda
    ]
}

# --------------------------------------------------
# 5. API Gateway HTTP API
# --------------------------------------------------

resource "aws_apigatewayv2_api" "contact_form" {
    name = "${local.prefix}api"
    protocol_type = "HTTP"
    ip_address_type = "dualstack"

    cors_configuration {
        allow_origins = [var.website_origin]
        allow_methods = ["POST"]
        allow_headers = ["content-type"]
        max_age = 300
    }
}

# --------------------------------------------------
# 6. API Gateway - Lambda integration
# --------------------------------------------------

resource "aws_apigatewayv2_integration" "lambda" {
    api_id = aws_apigatewayv2_api.contact_form.id

    integration_type = "AWS_PROXY"
    integration_uri = aws_lambda_function.handler.invoke_arn
    integration_method = "POST"

    payload_format_version = "2.0"
}

# --------------------------------------------------
# 7. API Gateway route
# --------------------------------------------------

resource "aws_apigatewayv2_route" "contact_form" {
    api_id = aws_apigatewayv2_api.contact_form.id

    route_key = "POST /contact"
    target = "integrations/${aws_apigatewayv2_integration.lambda.id}"
}

# --------------------------------------------------
# 8. API Gateway default stage
# --------------------------------------------------

resource "aws_apigatewayv2_stage" "default" {
    api_id = aws_apigatewayv2_api.contact_form.id

    name = "$default"
    auto_deploy = true
}

# --------------------------------------------------
# 9. Allow API Gateway to invoke Lambda
# --------------------------------------------------

resource "aws_lambda_permission" "api_gateway" {
    statement_id = "AllowApiGatewayInvoke"

    action = "lambda:InvokeFunction"
    function_name = aws_lambda_function.handler.function_name
    principal = "apigateway.amazonaws.com"

    source_arn = "${aws_apigatewayv2_api.contact_form.execution_arn}/*/*"
}
