# Application secrets, generated once and kept in Secrets Manager in the Region,
# encrypted with the data key. External Secrets copies them into Kubernetes
# Secrets named <service>-secrets, the names the deployments already use.

locals {
  db_services = ["catalog", "cart", "orders", "users"]
  db_host     = aws_db_instance.postgres.address

  database_url = {
    for s in local.db_services :
    s => "postgresql://${s}:${random_password.db[s].result}@${local.db_host}:5432/${s}_db?sslmode=require"
  }

  # base64url without padding: the format PiiCipher expects for its keys.
  pii_enc_key  = trimsuffix(replace(replace(random_bytes.pii["enc"].base64, "+", "-"), "/", "_"), "=")
  pii_hash_key = trimsuffix(replace(replace(random_bytes.pii["hash"].base64, "+", "-"), "/", "_"), "=")

  service_secrets = {
    catalog = {
      DATABASE_URL   = local.database_url["catalog"]
      INTERNAL_TOKEN = random_password.internal_token.result
    }
    cart = {
      DATABASE_URL   = local.database_url["cart"]
      INTERNAL_TOKEN = random_password.internal_token.result
    }
    orders = {
      DATABASE_URL   = local.database_url["orders"]
      INTERNAL_TOKEN = random_password.internal_token.result
      PII_ENC_KEY    = local.pii_enc_key
      PII_HASH_KEY   = local.pii_hash_key
      PII_KEY_ID     = "aws-1"
    }
    users = {
      DATABASE_URL      = local.database_url["users"]
      INTERNAL_TOKEN    = random_password.internal_token.result
      TOKEN_SIGNING_KEY = random_password.token_signing_key.result
    }
    notifications = {
      INTERNAL_TOKEN = random_password.internal_token.result
    }
  }
}

# Letters and digits only, so the values are safe inside connection URLs.
resource "random_password" "db" {
  for_each = toset(concat(["admin"], local.db_services))

  length  = 32
  special = false
}

resource "random_password" "internal_token" {
  length  = 48
  special = false
}

resource "random_password" "token_signing_key" {
  length  = 48
  special = false
}

resource "random_bytes" "pii" {
  for_each = toset(["enc", "hash"])
  length   = 32
}

resource "aws_secretsmanager_secret" "service" {
  for_each = local.service_secrets

  name                    = "${var.project}/${each.key}"
  description             = "Runtime settings for the ${each.key} service"
  kms_key_id              = aws_kms_key.data.arn
  recovery_window_in_days = 0 # `make down` then `make up` can reuse the name at once
}

resource "aws_secretsmanager_secret_version" "service" {
  for_each = local.service_secrets

  secret_id     = aws_secretsmanager_secret.service[each.key].id
  secret_string = jsonencode(each.value)
}

# Admin login plus each service's password, for the db-init job only.
resource "aws_secretsmanager_secret" "db_admin" {
  name                    = "${var.project}/db-admin"
  description             = "PostgreSQL admin login and per-service passwords for db-init"
  kms_key_id              = aws_kms_key.data.arn
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "db_admin" {
  secret_id = aws_secretsmanager_secret.db_admin.id
  secret_string = jsonencode(merge(
    {
      PGHOST     = local.db_host
      PGPORT     = "5432"
      PGUSER     = aws_db_instance.postgres.username
      PGPASSWORD = random_password.db["admin"].result
      PGDATABASE = "postgres"
      PGSSLMODE  = "require"
    },
    { for s in local.db_services : "${upper(s)}_DB_PASSWORD" => random_password.db[s].result },
  ))
}
