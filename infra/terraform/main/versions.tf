# Main stack: CI identity, the backup-writer identity, the config backup bucket
# and the heartbeat alarm. Apply infra/terraform/bootstrap first: the state
# bucket below exists only after the budget does.
terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.80.0, < 7.0.0"
    }
  }

  # The bucket name holds the account ID, so it comes from backend.hcl (ignored
  # by Git) or from a CI variable: terraform init -backend-config=backend.hcl
  backend "s3" {
    key          = "main/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
