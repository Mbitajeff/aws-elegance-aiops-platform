output "vpc_id" {
  description = "VPC id."
  value       = module.vpc.vpc_id
}

output "vpc_cidr_block" {
  description = "VPC range."
  value       = module.vpc.vpc_cidr_block
}

output "azs" {
  description = "The three Availability Zones in use."
  value       = local.azs
}

output "private_subnets" {
  description = "Subnets for nodes and pods."
  value       = module.vpc.private_subnets
}

output "intra_subnets" {
  description = "Subnets for the EKS control plane."
  value       = module.vpc.intra_subnets
}

output "public_subnets" {
  description = "Subnets for internet-facing load balancers."
  value       = module.vpc.public_subnets
}

output "database_subnet_group_name" {
  description = "RDS subnet group."
  value       = module.vpc.database_subnet_group_name
}
