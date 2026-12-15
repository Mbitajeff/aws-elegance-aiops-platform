# Data layer: one PostgreSQL instance in the isolated database subnets,
# encrypted with a customer managed KMS key that lives in Cape Town.
# Each service gets its own database and login inside it (created at deploy
# time, Phase 3), so no service can read another's data.

data "terraform_remote_state" "network" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/10-network.tfstate"
    region = var.region
  }
}

data "terraform_remote_state" "cluster" {
  backend = "s3"

  config = {
    bucket = var.state_bucket
    key    = "stacks/20-cluster.tfstate"
    region = var.region
  }
}

data "aws_caller_identity" "current" {}

locals {
  network = data.terraform_remote_state.network.outputs
  cluster = data.terraform_remote_state.cluster.outputs

  tags = {
    Project            = var.project
    Environment        = var.environment
    Owner              = var.owner
    ManagedBy          = "terraform"
    Stack              = "30-data"
    DataClassification = "confidential"
  }
}

# ---------------------------------------------------------------------------
# KMS key for shopper data. Created in af-south-1 and never replicated, so
# the data it protects can only be read in this Region (Kenya DPA, ADR-0010).
# ---------------------------------------------------------------------------

data "aws_iam_policy_document" "data_key" {
  statement {
    sid       = "AccountAdministration"
    actions   = ["kms:*"]
    resources = ["*"]

    principals {
      type        = "AWS"
      identifiers = ["arn:aws:iam::${data.aws_caller_identity.current.account_id}:root"]
    }
  }
}

resource "aws_kms_key" "data" {
  description             = "${var.project}: RDS storage, database secrets and personal data fields"
  enable_key_rotation     = true
  deletion_window_in_days = 7
  multi_region            = false
  policy                  = data.aws_iam_policy_document.data_key.json
}

resource "aws_kms_alias" "data" {
  name          = "alias/${var.project}-data"
  target_key_id = aws_kms_key.data.key_id
}

# ---------------------------------------------------------------------------
# Network access: only the cluster's nodes can reach port 5432.
# ---------------------------------------------------------------------------

resource "aws_security_group" "db" {
  name        = "${var.project}-db"
  description = "PostgreSQL, reachable only from EKS nodes"
  vpc_id      = local.network.vpc_id

  tags = {
    Name = "${var.project}-db"
  }
}

resource "aws_vpc_security_group_ingress_rule" "db_from_nodes" {
  security_group_id            = aws_security_group.db.id
  description                  = "PostgreSQL from EKS nodes (managed and Karpenter)"
  referenced_security_group_id = local.cluster.node_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}

resource "aws_vpc_security_group_ingress_rule" "db_from_cluster" {
  security_group_id            = aws_security_group.db.id
  description                  = "PostgreSQL from the EKS cluster security group"
  referenced_security_group_id = local.cluster.cluster_primary_security_group_id
  ip_protocol                  = "tcp"
  from_port                    = 5432
  to_port                      = 5432
}

# ---------------------------------------------------------------------------
# PostgreSQL
# ---------------------------------------------------------------------------

resource "aws_db_parameter_group" "postgres" {
  name_prefix = "${var.project}-pg${var.db_engine_version}-"
  family      = "postgres${var.db_engine_version}"
  description = "Elegance PostgreSQL settings"

  # Refuse unencrypted connections.
  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }

  # Log statements slower than half a second, for the observability phase.
  parameter {
    name  = "log_min_duration_statement"
    value = "500"
  }

  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_db_instance" "postgres" {
  identifier     = var.project
  engine         = "postgres"
  engine_version = var.db_engine_version
  instance_class = var.db_instance_class

  allocated_storage     = 20
  max_allocated_storage = 50
  storage_type          = "gp3"
  storage_encrypted     = true
  kms_key_id            = aws_kms_key.data.arn

  username = "elegance_admin"
  # Generated here and stored in Secrets Manager (elegance/db-admin) so the
  # in-cluster db-init job can create one database and login per service.
  # The value is in Terraform state, which is encrypted and private (bootstrap).
  password = random_password.db["admin"].result

  db_subnet_group_name   = local.network.database_subnet_group_name
  vpc_security_group_ids = [aws_security_group.db.id]
  parameter_group_name   = aws_db_parameter_group.postgres.name
  publicly_accessible    = false
  multi_az               = var.multi_az
  ca_cert_identifier     = "rds-ca-rsa2048-g1"

  iam_database_authentication_enabled = true
  enabled_cloudwatch_logs_exports     = ["postgresql", "upgrade"]

  # Windows in UTC: backups 03:00 to 04:00 and maintenance Sunday 04:00 to
  # 05:00 East Africa Time, when Kenyan shoppers are asleep.
  backup_retention_period    = var.backup_retention_days
  backup_window              = "00:00-01:00"
  maintenance_window         = "sun:01:00-sun:02:00"
  auto_minor_version_upgrade = true
  copy_tags_to_snapshot      = true

  deletion_protection       = var.deletion_protection
  skip_final_snapshot       = var.skip_final_snapshot
  final_snapshot_identifier = "${var.project}-final"
  apply_immediately         = true
}
