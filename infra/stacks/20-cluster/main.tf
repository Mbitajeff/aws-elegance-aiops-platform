# EKS for Elegance: a private-subnet cluster with a small managed node group
# for system pods, and Karpenter for everything else (Spot first).

data "terraform_remote_state" "network" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/10-network.tfstate"
    region = var.region
  }
}

locals {
  network = data.terraform_remote_state.network.outputs

  tags = {
    Project     = var.project
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Stack       = "20-cluster"
  }
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "21.30.2"

  name               = var.project
  kubernetes_version = var.kubernetes_version

  vpc_id                   = local.network.vpc_id
  subnet_ids               = local.network.private_subnets
  control_plane_subnet_ids = local.network.intra_subnets

  # Reachable privately from inside the VPC, and publicly only from your IP.
  endpoint_private_access      = true
  endpoint_public_access       = true
  endpoint_public_access_cidrs = var.admin_cidrs

  # The identity running Terraform becomes cluster admin through an access entry.
  enable_cluster_creator_admin_permissions = true

  # Audit trail for who did what in the cluster (kept 30 days).
  enabled_log_types                      = ["api", "audit", "authenticator"]
  cloudwatch_log_group_retention_in_days = var.log_retention_days

  # Kubernetes Secrets are envelope-encrypted with a KMS key the module creates.

  addons = {
    vpc-cni = {
      before_compute = true
    }
    eks-pod-identity-agent = {
      before_compute = true
    }
    kube-proxy     = {}
    coredns        = {}
    metrics-server = {}
  }

  eks_managed_node_groups = {
    system = {
      ami_type       = "AL2023_x86_64_STANDARD"
      instance_types = var.system_instance_types

      # One node in each of two zones at least; Karpenter adds the rest.
      min_size     = 2
      max_size     = 3
      desired_size = 2

      labels = {
        # Karpenter's own pods run here, never on nodes Karpenter manages.
        "karpenter.sh/controller" = "true"
      }
    }
  }

  node_security_group_tags = {
    # Karpenter gives its nodes the security group carrying this tag.
    "karpenter.sh/discovery" = var.project
  }
}

module "karpenter" {
  source  = "terraform-aws-modules/eks/aws//modules/karpenter"
  version = "21.30.2"

  cluster_name = module.eks.cluster_name

  # Fixed name: the EC2NodeClass in 40-platform refers to it.
  node_iam_role_use_name_prefix = false
  node_iam_role_name            = "${var.project}-karpenter-node"

  create_pod_identity_association = true

  # Session Manager instead of SSH: no open port 22, and every session is logged.
  node_iam_role_additional_policies = {
    AmazonSSMManagedInstanceCore = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
  }
}

# ---------------------------------------------------------------------------
# Nightly reminder, on Nairobi time: while this stack exists, an email goes
# out every evening saying the cluster is still running (and costing money).
# ---------------------------------------------------------------------------

data "aws_sns_topic" "alerts" {
  name = "${var.project}-alerts"
}

data "aws_iam_policy_document" "scheduler_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }
  }
}

data "aws_iam_policy_document" "scheduler_publish" {
  statement {
    actions   = ["sns:Publish"]
    resources = [data.aws_sns_topic.alerts.arn]
  }

  # The topic is encrypted with the platform key (bootstrap).
  statement {
    actions   = ["kms:GenerateDataKey*", "kms:Decrypt"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "kms:ViaService"
      values   = ["sns.${var.region}.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "reminder" {
  name               = "${var.project}-cluster-reminder"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume.json
}

resource "aws_iam_role_policy" "reminder" {
  name   = "publish-reminder"
  role   = aws_iam_role.reminder.id
  policy = data.aws_iam_policy_document.scheduler_publish.json
}

resource "aws_scheduler_schedule" "reminder" {
  name                         = "${var.project}-cluster-still-running"
  description                  = "Daily email while the EKS cluster exists."
  schedule_expression          = "cron(0 ${var.reminder_hour_eat} * * ? *)"
  schedule_expression_timezone = "Africa/Nairobi"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = data.aws_sns_topic.alerts.arn
    role_arn = aws_iam_role.reminder.arn
    input    = "Elegance: the EKS cluster '${var.project}' is still running in ${var.region}. If you are done for the day, run `make down` to stop the charges."
  }
}
