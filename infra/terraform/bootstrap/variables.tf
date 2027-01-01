variable "aws_account_id" {
  description = "The 12-digit AWS account ID. Terraform refuses to touch any other account."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{12}$", var.aws_account_id))
    error_message = "aws_account_id must be exactly 12 digits."
  }
}

variable "aws_region" {
  description = "AWS Region. One Region only, so that nothing is created elsewhere by mistake."
  type        = string
  default     = "us-east-1"

  validation {
    condition     = var.aws_region == "us-east-1"
    error_message = "This project uses us-east-1 only. Change this check on purpose, never by accident."
  }
}

variable "alert_email" {
  description = "Address that receives the budget alerts. Kept out of Git and out of plan output."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@[:space:]]+@[^@[:space:]]+\\.[^@[:space:]]+$", var.alert_email))
    error_message = "alert_email must be one e-mail address."
  }
}
