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

variable "vpc_cidr" {
  description = "VPC range."
  type        = string
  default     = "10.40.0.0/16"
}

variable "exclude_zone_ids" {
  description = "Zone IDs to skip. use1-az3 has limited capacity and EKS refuses control planes there for many accounts."
  type        = list(string)
  default     = ["use1-az3"]
}

variable "flow_log_retention_days" {
  description = "How long VPC flow logs are kept in CloudWatch."
  type        = number
  default     = 30
}
