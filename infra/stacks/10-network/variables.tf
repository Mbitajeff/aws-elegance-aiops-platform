variable "region" {
  description = "Workload Region. Cape Town is the closest full AWS Region to Kenya."
  type        = string
  default     = "af-south-1"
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
  description = "VPC range. 10.40.200.0/22 is kept free for the announced Nairobi Local Zone."
  type        = string
  default     = "10.40.0.0/16"
}

variable "flow_log_retention_days" {
  description = "How long VPC flow logs are kept in CloudWatch."
  type        = number
  default     = 30
}
