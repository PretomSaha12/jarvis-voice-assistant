# Bootstrap stack: the cost guard and the Terraform state bucket.
# Its own state stays local (ignored by Git) because it creates the bucket
# that holds every other state.
terraform {
  required_version = ">= 1.10.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = ">= 5.80.0, < 7.0.0"
    }
  }
}
