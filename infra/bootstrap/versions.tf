terraform {
  # 1.10+ for S3 native state locking (use_lockfile). OpenTofu 1.10+ works too.
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.75"
    }
  }

  # Bootstrap creates the state bucket, so its own state stays local
  # (infra/bootstrap/terraform.tfstate, git-ignored). Keep that file safe.
}

provider "aws" {
  region = var.region

  default_tags {
    tags = local.tags
  }
}
