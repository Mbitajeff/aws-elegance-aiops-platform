output "karpenter_version" {
  description = "Karpenter version installed."
  value       = helm_release.karpenter.version
}

output "lb_controller_role_arn" {
  description = "IAM role the AWS Load Balancer Controller uses through Pod Identity."
  value       = module.lb_controller_identity.iam_role_arn
}

output "alb_security_group_name" {
  description = "Security group the storefront Ingress attaches to its ALB."
  value       = aws_security_group.alb_cloudfront.name
}

output "argocd_password_command" {
  description = "Prints the initial Argo CD admin password."
  value       = "kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d; echo"
}
