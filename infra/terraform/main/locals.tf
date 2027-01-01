locals {
  state_bucket_name  = "jarvis-tfstate-${var.aws_account_id}-${var.aws_region}"
  state_key          = "main/terraform.tfstate"
  backup_bucket_name = "jarvis-config-backup-${var.aws_account_id}-${var.aws_region}"

  # The exporter on the server uses the same three values.
  backup_prefix       = "config"
  heartbeat_namespace = "Jarvis"
  heartbeat_metric    = "GatewayHeartbeat"

  github_oidc_url = "https://token.actions.githubusercontent.com"

  # How GitHub names this repository in a token's subject. Repositories created
  # after 2026-07-15 have the owner's and the repository's number in it, and the
  # numbers cannot be left out. A name can be
  # given up and taken by someone else, a number cannot.
  # https://docs.github.com/en/actions/reference/security/oidc
  github_subject = "${split("/", var.github_repository)[0]}@${var.github_owner_id}/${split("/", var.github_repository)[1]}@${var.github_repository_id}"

  tags = {
    Project   = "jarvis"
    ManagedBy = "terraform"
    Stack     = "main"
  }
}
