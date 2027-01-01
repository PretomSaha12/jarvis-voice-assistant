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
  description = "Address that receives the heartbeat alarm. Kept out of Git and out of plan output."
  type        = string
  sensitive   = true

  validation {
    condition     = can(regex("^[^@[:space:]]+@[^@[:space:]]+\\.[^@[:space:]]+$", var.alert_email))
    error_message = "alert_email must be one e-mail address."
  }
}

variable "github_repository" {
  description = "The GitHub repository allowed to assume the plan role, as owner/name."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+$", var.github_repository))
    error_message = "github_repository must look like owner/name, with no wildcard."
  }
}

variable "github_owner_id" {
  description = "GitHub's number for the repository's owner. It is part of the token's subject (locals.tf)."
  type        = string

  validation {
    condition     = can(regex("^[1-9][0-9]*$", var.github_owner_id))
    error_message = "github_owner_id must be GitHub's number for the owner: digits only."
  }
}

variable "github_repository_id" {
  description = "GitHub's number for the repository. It is part of the token's subject (locals.tf)."
  type        = string

  validation {
    condition     = can(regex("^[1-9][0-9]*$", var.github_repository_id))
    error_message = "github_repository_id must be GitHub's number for the repository: digits only."
  }
}

variable "create_github_oidc_provider" {
  description = "An account can hold only one GitHub OIDC provider. Set false to reuse one that already exists."
  type        = bool
  default     = true
}

variable "backup_noncurrent_days" {
  description = "Days an overwritten backup version is kept before S3 deletes it."
  type        = number
  default     = 90

  validation {
    condition     = var.backup_noncurrent_days >= 7 && var.backup_noncurrent_days <= 365
    error_message = "backup_noncurrent_days must be between 7 and 365."
  }
}

variable "heartbeat_period_seconds" {
  description = "Length of one heartbeat period. The server sends one heartbeat per period."
  type        = number
  default     = 300

  validation {
    condition     = contains([300, 900, 3600], var.heartbeat_period_seconds)
    error_message = "heartbeat_period_seconds must be 300, 900 or 3600."
  }
}

variable "heartbeat_missed_periods" {
  description = "Consecutive periods without a healthy heartbeat before the alarm e-mails."
  type        = number
  default     = 3

  validation {
    condition     = var.heartbeat_missed_periods >= 2 && var.heartbeat_missed_periods <= 12
    error_message = "heartbeat_missed_periods must be between 2 and 12."
  }
}
