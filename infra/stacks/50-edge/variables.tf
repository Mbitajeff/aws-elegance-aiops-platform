variable "region" {
  description = "Workload Region (where the storefront ALB lives)."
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

variable "price_class" {
  description = "PriceClass_200 is the cheapest class that includes the Nairobi edge (PriceClass_100 is North America and Europe only)."
  type        = string
  default     = "PriceClass_200"
}

variable "rate_limit_per_5_min" {
  description = "Requests one IP may make in 5 minutes before WAF blocks it. Generous on purpose: Kenyan mobile networks put many shoppers behind one shared IP (carrier-grade NAT)."
  type        = number
  default     = 2000
}
