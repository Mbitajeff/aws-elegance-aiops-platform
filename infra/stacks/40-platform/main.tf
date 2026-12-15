# Cluster platform: Karpenter (node autoscaling, Spot first) and the AWS Load
# Balancer Controller (ALB for the storefront). GitOps, secrets and image
# signature checks are in gitops.tf. Observability arrives in Phase 4.

data "terraform_remote_state" "network" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/10-network.tfstate"
    region = var.region
  }
}

data "terraform_remote_state" "cluster" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/20-cluster.tfstate"
    region = var.region
  }
}

data "terraform_remote_state" "data" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/30-data.tfstate"
    region = var.region
  }
}

data "aws_caller_identity" "current" {}

data "aws_ecrpublic_authorization_token" "token" {
  provider = aws.virginia
}

locals {
  network    = data.terraform_remote_state.network.outputs
  cluster    = data.terraform_remote_state.cluster.outputs
  data       = data.terraform_remote_state.data.outputs
  account_id = data.aws_caller_identity.current.account_id

  tags = {
    Project     = var.project
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Stack       = "40-platform"
  }
}

# ---------------------------------------------------------------------------
# Karpenter
# ---------------------------------------------------------------------------

resource "helm_release" "karpenter" {
  name                = "karpenter"
  namespace           = "kube-system"
  repository          = "oci://public.ecr.aws/karpenter"
  repository_username = data.aws_ecrpublic_authorization_token.token.user_name
  repository_password = data.aws_ecrpublic_authorization_token.token.password
  chart               = "karpenter"
  version             = var.karpenter_version
  wait                = true

  values = [
    yamlencode({
      replicas     = 2
      nodeSelector = { "karpenter.sh/controller" = "true" }
      dnsPolicy    = "Default"
      settings = {
        clusterName       = local.cluster.cluster_name
        clusterEndpoint   = local.cluster.cluster_endpoint
        interruptionQueue = local.cluster.karpenter_queue_name
      }
      webhook = { enabled = false }
    })
  ]
}

# NodePool and EC2NodeClass, packaged as a tiny local chart so Terraform can
# apply them after Karpenter's CRDs exist.
resource "helm_release" "karpenter_nodes" {
  name      = "karpenter-nodes"
  namespace = "kube-system"
  chart     = "${path.module}/charts/karpenter-nodes"

  values = [
    yamlencode({
      clusterName = local.cluster.cluster_name
      nodeRole    = local.cluster.karpenter_node_role_name
      zones       = local.network.azs
      cpuLimit    = var.karpenter_cpu_limit
      tags        = local.tags
    })
  ]

  depends_on = [helm_release.karpenter]
}

# ---------------------------------------------------------------------------
# AWS Load Balancer Controller, with its AWS permissions through Pod Identity
# (no long-lived keys, no IRSA annotations).
# ---------------------------------------------------------------------------

module "lb_controller_identity" {
  source  = "terraform-aws-modules/eks-pod-identity/aws"
  version = "2.12.0"

  name = "${var.project}-aws-lb-controller"

  attach_aws_lb_controller_policy = true

  associations = {
    controller = {
      cluster_name    = local.cluster.cluster_name
      namespace       = "kube-system"
      service_account = "aws-load-balancer-controller"
    }
  }
}

resource "helm_release" "lb_controller" {
  name       = "aws-load-balancer-controller"
  namespace  = "kube-system"
  repository = "https://aws.github.io/eks-charts"
  chart      = "aws-load-balancer-controller"
  version    = var.lb_controller_chart_version
  wait       = true

  values = [
    yamlencode({
      clusterName  = local.cluster.cluster_name
      region       = var.region
      vpcId        = local.network.vpc_id
      replicaCount = 2
      serviceAccount = {
        create = true
        name   = "aws-load-balancer-controller"
      }
      # Keep it on the stable system nodes, beside Karpenter.
      nodeSelector = { "karpenter.sh/controller" = "true" }
    })
  ]

  depends_on = [module.lb_controller_identity, helm_release.karpenter_nodes]
}
