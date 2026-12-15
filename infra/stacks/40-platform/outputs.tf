output "karpenter_version" {
  description = "Karpenter version installed."
  value       = helm_release.karpenter.version
}

output "lb_controller_role_arn" {
  description = "IAM role the AWS Load Balancer Controller uses through Pod Identity."
  value       = module.lb_controller_identity.iam_role_arn
}
