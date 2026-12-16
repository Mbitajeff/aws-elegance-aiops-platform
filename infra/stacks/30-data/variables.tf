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

variable "db_instance_class" {
  description = "RDS instance size. db.t3.micro keeps the demo cheap."
  type        = string
  default     = "db.t3.micro"
}

variable "db_engine_version" {
  description = "PostgreSQL major version."
  type        = string
  default     = "17"
}

variable "multi_az" {
  description = "Standby copy in a second zone. true for production; false keeps the demo at half the cost."
  type        = bool
  default     = false
}

variable "deletion_protection" {
  description = "Block deletes of the database. false so `make down` can remove it."
  type        = bool
  default     = false
}

variable "skip_final_snapshot" {
  description = "Skip the snapshot on delete. The demo data is fictional and re-seeded on start."
  type        = bool
  default     = true
}

variable "backup_retention_days" {
  description = "Days of automated backups."
  type        = number
  default     = 7
}
