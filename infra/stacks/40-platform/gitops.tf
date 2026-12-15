# GitOps and supply chain:
#   External Secrets: copies elegance/* from Secrets Manager into Kubernetes.
#   Kyverno: admits Elegance images only if CI on main signed them (cosign).
#   Argo CD: deploys deploy/k8s/overlays/eks from GitHub, and keeps it in sync.

# ---------------------------------------------------------------------------
# External Secrets Operator
# ---------------------------------------------------------------------------

module "external_secrets_identity" {
  source  = "terraform-aws-modules/eks-pod-identity/aws"
  version = "2.12.0"

  name = "${var.project}-external-secrets"

  attach_external_secrets_policy        = true
  external_secrets_secrets_manager_arns = ["arn:aws:secretsmanager:${var.region}:${local.account_id}:secret:${var.project}/*"]
  external_secrets_kms_key_arns         = [local.data.data_kms_key_arn]
  external_secrets_kms_decrypt_all_keys = false

  associations = {
    controller = {
      cluster_name    = local.cluster.cluster_name
      namespace       = "external-secrets"
      service_account = "external-secrets"
    }
  }
}

resource "helm_release" "external_secrets" {
  name             = "external-secrets"
  namespace        = "external-secrets"
  create_namespace = true
  repository       = "https://charts.external-secrets.io"
  chart            = "external-secrets"
  version          = var.external_secrets_chart_version
  wait             = true

  values = [
    yamlencode({
      installCRDs    = true
      serviceAccount = { name = "external-secrets" }
    })
  ]

  depends_on = [module.external_secrets_identity, helm_release.karpenter_nodes]
}

# ---------------------------------------------------------------------------
# Kyverno: signature checks at admission
# ---------------------------------------------------------------------------

module "kyverno_identity" {
  source  = "terraform-aws-modules/eks-pod-identity/aws"
  version = "2.12.0"

  name = "${var.project}-kyverno"

  # Read-only access to ECR, to fetch image signatures.
  additional_policy_arns = {
    ecr_read = "arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly"
  }

  associations = {
    admission = {
      cluster_name    = local.cluster.cluster_name
      namespace       = "kyverno"
      service_account = "kyverno-admission-controller"
    }
  }
}

resource "helm_release" "kyverno" {
  name             = "kyverno"
  namespace        = "kyverno"
  create_namespace = true
  repository       = "https://kyverno.github.io/kyverno"
  chart            = "kyverno"
  version          = var.kyverno_chart_version
  wait             = true

  values = [
    yamlencode({
      admissionController = {
        replicas = 3
        rbac = {
          serviceAccount = { name = "kyverno-admission-controller" }
        }
      }
    })
  ]

  depends_on = [module.kyverno_identity, helm_release.karpenter_nodes]
}

resource "helm_release" "policies" {
  name      = "elegance-policies"
  namespace = "kyverno"
  chart     = "${path.module}/charts/elegance-policies"

  values = [
    yamlencode({
      registry  = "${local.account_id}.dkr.ecr.${var.region}.amazonaws.com"
      project   = var.project
      namespace = var.project
      signer    = "https://github.com/${var.github_repository}/.github/workflows/ci.yml@refs/heads/${var.gitops_revision}"
    })
  ]

  depends_on = [helm_release.kyverno]
}

# ---------------------------------------------------------------------------
# Argo CD
# ---------------------------------------------------------------------------

resource "helm_release" "argocd" {
  name             = "argocd"
  namespace        = "argocd"
  create_namespace = true
  repository       = "https://argoproj.github.io/argo-helm"
  chart            = "argo-cd"
  version          = var.argocd_chart_version
  wait             = true

  values = [
    yamlencode({
      # Reached with `make argocd` (port-forward), so TLS ends at kubectl.
      configs = {
        params = { "server.insecure" = true }
      }
      dex           = { enabled = false }
      notifications = { enabled = false }
    })
  ]

  depends_on = [helm_release.karpenter_nodes]
}

resource "helm_release" "apps" {
  name      = "elegance-apps"
  namespace = "argocd"
  chart     = "${path.module}/charts/elegance-apps"

  values = [
    yamlencode({
      project  = var.project
      repoURL  = "https://github.com/${var.github_repository}.git"
      revision = var.gitops_revision
      path     = "deploy/k8s/overlays/eks"
    })
  ]

  # The app needs ExternalSecret CRDs, the signature policy and the ALB controller first.
  depends_on = [helm_release.argocd, helm_release.external_secrets, helm_release.policies, helm_release.lb_controller]
}

# ---------------------------------------------------------------------------
# Load balancer security group: only CloudFront may connect. The storefront
# Ingress refers to it by name (alb.ingress.kubernetes.io/security-groups).
# ---------------------------------------------------------------------------

data "aws_ec2_managed_prefix_list" "cloudfront" {
  name = "com.amazonaws.global.cloudfront.origin-facing"
}

resource "aws_security_group" "alb_cloudfront" {
  name        = "${var.project}-alb-cloudfront"
  description = "Storefront ALB: HTTP from CloudFront edge locations only"
  vpc_id      = local.network.vpc_id

  tags = {
    Name = "${var.project}-alb-cloudfront"
  }
}

resource "aws_vpc_security_group_ingress_rule" "alb_from_cloudfront" {
  security_group_id = aws_security_group.alb_cloudfront.id
  description       = "HTTP from CloudFront origin-facing servers"
  prefix_list_id    = data.aws_ec2_managed_prefix_list.cloudfront.id
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
}

resource "aws_vpc_security_group_egress_rule" "alb_to_pods" {
  security_group_id = aws_security_group.alb_cloudfront.id
  description       = "To storefront pods inside the VPC"
  cidr_ipv4         = local.network.vpc_cidr_block
  ip_protocol       = "tcp"
  from_port         = 8080
  to_port           = 8080
}
