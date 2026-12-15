#!/bin/sh
# Create one login and one database per service on RDS, idempotently.
# Runs as the db-init Job on every Argo CD sync; connection settings (PGHOST,
# PGUSER, PGPASSWORD, PGSSLMODE ...) and <SERVICE>_DB_PASSWORD come from the
# db-init-secrets Secret.
set -eu

for svc in catalog cart orders users; do
  upper=$(echo "$svc" | tr '[:lower:]' '[:upper:]')
  pw=$(printenv "${upper}_DB_PASSWORD")
  psql -v ON_ERROR_STOP=1 -q -v svc="$svc" -v db="${svc}_db" -v pw="$pw" <<'SQL'
SELECT format('CREATE ROLE %I LOGIN', :'svc')
 WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'svc') \gexec
ALTER ROLE :"svc" WITH LOGIN PASSWORD :'pw';
-- The admin must be a member of a role to make it a database owner on RDS.
GRANT :"svc" TO CURRENT_USER;
SELECT format('CREATE DATABASE %I OWNER %I', :'db', :'svc')
 WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'db') \gexec
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
SQL
  echo "ready: ${svc}_db"
done
