variable "region" {
  description = "Workload Region."
  type        = string
  default     = "af-south-1"
}

variable "project" {
  description = "Name used for every resource."
  type        = string
  default     = "elegance"
}

variable "environment" {
  description = "Environment tag."
  type        = string
  default     = "dev"
}

variable "owner" {
  description = "Owner tag."
  type        = string
  default     = "jeff-mbita"
}

variable "state_bucket" {
  description = "S3 bucket with the state of the other stacks (set by scripts/infra.sh)."
  type        = string
}

variable "karpenter_version" {
  description = "Karpenter chart and controller version."
  type        = string
  default     = "1.15.4"
}

variable "lb_controller_chart_version" {
  description = "AWS Load Balancer Controller chart version."
  type        = string
  default     = "3.8.0"
}

variable "karpenter_cpu_limit" {
  description = "Most vCPUs Karpenter may run at once: a hard cap on what a runaway deploy can cost."
  type        = number
  default     = 16
}

variable "external_secrets_chart_version" {
  description = "External Secrets Operator chart version."
  type        = string
  default     = "2.15.0"
}

variable "kyverno_chart_version" {
  description = "Kyverno chart version (Kyverno 1.19)."
  type        = string
  default     = "3.9.2"
}

variable "argocd_chart_version" {
  description = "Argo CD chart version (Argo CD 3.6)."
  type        = string
  default     = "10.20.12"
}

variable "github_repository" {
  description = "Repository Argo CD deploys from, and whose CI identity signs the images."
  type        = string
  default     = "Mbitajeff/aws-elegance-aiops-platform"
}

variable "gitops_revision" {
  description = "Branch Argo CD follows."
  type        = string
  default     = "main"
}
