variable "region" {
  description = "Workload Region. N. Virginia: the cheapest AWS Region, with every service Elegance uses (AgentCore included)."
  type        = string
  default     = "us-east-1"
}

variable "project" {
  description = "Name used for every resource; also the EKS cluster name."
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

variable "kubernetes_version" {
  description = "EKS Kubernetes version."
  type        = string
  default     = "1.36"
}

variable "admin_cidrs" {
  description = "Networks allowed to reach the Kubernetes API. scripts/infra.sh sets your current public IP (/32)."
  type        = list(string)

  validation {
    condition     = length(var.admin_cidrs) > 0 && !contains(var.admin_cidrs, "0.0.0.0/0")
    error_message = "Give at least one CIDR, and not 0.0.0.0/0: the API must not be open to the whole internet."
  }
}

variable "system_instance_types" {
  description = "Instance types for the small managed node group that runs Karpenter and cluster add-ons."
  type        = list(string)
  default     = ["t3.medium", "t3a.medium"]
}

variable "log_retention_days" {
  description = "How long EKS control plane logs are kept."
  type        = number
  default     = 30
}

variable "reminder_hour_eat" {
  description = "Hour (East Africa Time) for the daily 'cluster still running' email."
  type        = number
  default     = 21

  validation {
    condition     = var.reminder_hour_eat >= 0 && var.reminder_hour_eat <= 23
    error_message = "reminder_hour_eat must be between 0 and 23."
  }
}
