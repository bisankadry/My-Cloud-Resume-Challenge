
variable "aws_region" {
  description = "AWS region for the contact form backend"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Name used to identify contact form resources"
  type        = string
  default     = "resume-contact-form"
}

variable "website_origin" {
  description = "Exact HTTPS origin of the deployed resume website"
  type        = string

  validation {
    condition     = can(regex("^https://[^/]+$", var.website_origin))
    error_message = "website_origin must be an HTTPS origin without a trailing path."
  }
}

variable "ses_sender_email" {
  description = "Verified domain address used to send notifications"
  type        = string
  default     = "contact@bisankadry.link"
}

variable "ses_recipient_email" {
  description = "Email address receiving contact form submissions"
  type        = string
  default     = "beeso1999@gmail.com"
}

variable "ses_identity_name" {
  description = "The verified SES domain identity, without https://"
  type        = string
  default     = "bisankadry.link"
}

variable "lambda_runtime" {
  description = "The runtime used by the Lambda function"
  type        = string
  default     = "python3.12"
}

variable "log_retention_days" {
  description = "The number of days CloudWatch logs will remain in the Log Group"
  type        = number
  default     = 14
}