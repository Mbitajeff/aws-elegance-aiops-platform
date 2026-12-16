variable "region" {
  description = "Workload Region. N. Virginia: the cheapest AWS Region, with every service Elegance uses (AgentCore included)."
  type        = string
  default     = "us-east-1"
}

variable "project" {
  description = "Name used for every resource."
  type        = string
  default     = "elegance"
}

variable "owner" {
  description = "Owner tag, so every resource in the bill can be traced to a person."
  type        = string
  default     = "jeff-mbita"
}

variable "alert_email" {
  description = "Email that receives budget warnings and the nightly 'cluster still running' reminder."
  type        = string

  validation {
    condition     = can(regex("^[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", var.alert_email))
    error_message = "alert_email must be an email address."
  }
}

variable "monthly_budget_usd" {
  description = "Monthly AWS budget in US dollars (AWS bills in USD). 25 USD is about KSh 3,200."
  type        = number
  default     = 25
}

variable "services" {
  description = "One ECR repository per service image."
  type        = list(string)
  default     = ["web", "catalog", "cart", "orders", "users", "notifications"]
}

variable "github_repository" {
  description = "GitHub repository (owner/name) whose main-branch workflows may push images."
  type        = string
  default     = "Mbitajeff/aws-elegance-aiops-platform"
}

variable "create_github_oidc_provider" {
  description = "false if this AWS account already has the GitHub OIDC provider (an account can only have one)."
  type        = bool
  default     = true
}
