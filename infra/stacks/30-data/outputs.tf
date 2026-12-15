output "db_endpoint" {
  description = "PostgreSQL host name."
  value       = aws_db_instance.postgres.address
}

output "db_port" {
  description = "PostgreSQL port."
  value       = aws_db_instance.postgres.port
}

output "secret_names" {
  description = "Secrets Manager secrets the cluster reads through External Secrets."
  value       = sort(concat([for k, s in aws_secretsmanager_secret.service : s.name], [aws_secretsmanager_secret.db_admin.name]))
}

output "data_kms_key_arn" {
  description = "KMS key for shopper data, in af-south-1 only."
  value       = aws_kms_key.data.arn
}

output "db_security_group_id" {
  description = "Security group in front of PostgreSQL."
  value       = aws_security_group.db.id
}
