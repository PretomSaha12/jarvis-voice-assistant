provider "aws" {
  region = var.aws_region

  # Refuse to run against any account other than the one named in terraform.tfvars.
  allowed_account_ids = [var.aws_account_id]

  default_tags {
    tags = local.tags
  }
}
