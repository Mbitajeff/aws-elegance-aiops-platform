output "cluster_name" {
  description = "EKS cluster name."
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "Kubernetes API endpoint."
  value       = module.eks.cluster_endpoint
}

output "cluster_certificate_authority_data" {
  description = "Cluster CA, base64."
  value       = module.eks.cluster_certificate_authority_data
}

output "node_security_group_id" {
  description = "Security group of every node (managed and Karpenter)."
  value       = module.eks.node_security_group_id
}

output "cluster_primary_security_group_id" {
  description = "Security group EKS attaches to the control plane and managed nodes."
  value       = module.eks.cluster_primary_security_group_id
}

output "karpenter_queue_name" {
  description = "SQS queue Karpenter watches for Spot interruptions."
  value       = module.karpenter.queue_name
}

output "karpenter_node_role_name" {
  description = "IAM role for nodes Karpenter launches."
  value       = module.karpenter.node_iam_role_name
}

output "kubeconfig_command" {
  description = "Run this to point kubectl at the cluster."
  value       = "aws eks update-kubeconfig --region ${var.region} --name ${module.eks.cluster_name}"
}
