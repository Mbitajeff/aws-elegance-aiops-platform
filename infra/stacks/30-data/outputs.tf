output "db_endpoint" {
  description = "PostgreSQL host name."
  value       = aws_db_instance.postgres.address
}

output "db_port" {
  description = "PostgreSQL port."
  value       = aws_db_instance.postgres.port
}

output "db_master_secret_arn" {
  description = "Secrets Manager secret with the admin password (created by RDS)."
  value       = aws_db_instance.postgres.master_user_secret[0].secret_arn
}

output "data_kms_key_arn" {
  description = "KMS key for shopper data, in af-south-1 only."
  value       = aws_kms_key.data.arn
}

output "db_security_group_id" {
  description = "Security group in front of PostgreSQL."
  value       = aws_security_group.db.id
}
