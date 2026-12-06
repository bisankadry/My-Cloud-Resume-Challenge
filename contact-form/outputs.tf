
output "contact_form_api_endpoint" {
    description = "API Gateway endpoint for the contact form"

    value = "${aws_apigatewayv2_api.contact_form.api_endpoint}/contact"
}
