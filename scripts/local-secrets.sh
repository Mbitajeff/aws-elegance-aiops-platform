#!/usr/bin/env bash
# Generate random local secrets for the kind overlay (never committed).
# Re-running keeps existing files, so data written with old values stays readable.
set -euo pipefail
dir="deploy/k8s/overlays/local/secrets"
mkdir -p "$dir"
rand() { python3 -c 'import secrets;print(secrets.token_urlsafe(32))'; }

[[ -f $dir/postgres.env ]] || cat > "$dir/postgres.env" <<ENV
POSTGRES_PASSWORD=$(rand)
CATALOG_DB_PASSWORD=$(rand)
CART_DB_PASSWORD=$(rand)
ORDERS_DB_PASSWORD=$(rand)
USERS_DB_PASSWORD=$(rand)
ENV
# shellcheck disable=SC1091
source "$dir/postgres.env"
internal=$(rand)

[[ -f $dir/catalog.env ]] || cat > "$dir/catalog.env" <<ENV
DATABASE_URL=postgresql://catalog:${CATALOG_DB_PASSWORD}@postgres:5432/catalog_db
INTERNAL_TOKEN=$internal
ENV

[[ -f $dir/cart.env ]] || cat > "$dir/cart.env" <<ENV
DATABASE_URL=postgresql://cart:${CART_DB_PASSWORD}@postgres:5432/cart_db
INTERNAL_TOKEN=$internal
ENV

[[ -f $dir/orders.env ]] || cat > "$dir/orders.env" <<ENV
DATABASE_URL=postgresql://orders:${ORDERS_DB_PASSWORD}@postgres:5432/orders_db
INTERNAL_TOKEN=$internal
ENV

[[ -f $dir/users.env ]] || cat > "$dir/users.env" <<ENV
DATABASE_URL=postgresql://users:${USERS_DB_PASSWORD}@postgres:5432/users_db
INTERNAL_TOKEN=$internal
TOKEN_SIGNING_KEY=$(rand)
ENV

echo "local secrets ready in $dir"
