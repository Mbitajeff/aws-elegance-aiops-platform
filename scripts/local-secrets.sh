#!/usr/bin/env bash
# Generate random local secrets for the kind overlay (never committed).
# Re-running keeps existing files, so data written with old values stays readable.
set -euo pipefail
dir="deploy/k8s/overlays/local/secrets"
mkdir -p "$dir"
rand() { python3 -c 'import secrets;print(secrets.token_urlsafe(32))'; }
# 32 random bytes, base64url: the format PiiCipher expects for PII keys.
key() { python3 -c 'import base64,secrets;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode())'; }

[[ -f $dir/postgres.env ]] || cat > "$dir/postgres.env" <<ENV
POSTGRES_PASSWORD=$(rand)
CATALOG_DB_PASSWORD=$(rand)
CART_DB_PASSWORD=$(rand)
ORDERS_DB_PASSWORD=$(rand)
USERS_DB_PASSWORD=$(rand)
ENV
# shellcheck disable=SC1091
source "$dir/postgres.env"
# One shared token for service-to-service calls. Reuse it if an earlier run created it,
# so files added later (for example notifications.env) match the existing ones.
internal=$(sed -n 's/^INTERNAL_TOKEN=//p' "$dir/catalog.env" 2>/dev/null || true)
internal=${internal:-$(rand)}

[[ -f $dir/catalog.env ]] || cat > "$dir/catalog.env" <<ENV
DATABASE_URL=postgresql://catalog:${CATALOG_DB_PASSWORD}@postgres:5432/catalog_db
INTERNAL_TOKEN=$internal
ENV

[[ -f $dir/cart.env ]] || cat > "$dir/cart.env" <<ENV
DATABASE_URL=postgresql://cart:${CART_DB_PASSWORD}@postgres:5432/cart_db
INTERNAL_TOKEN=$internal
ENV

# Phase 0 created orders.env without PII keys: add them once, keep everything else.
if [[ -f $dir/orders.env ]] && ! grep -q '^PII_ENC_KEY=' "$dir/orders.env"; then
  printf 'PII_ENC_KEY=%s\nPII_HASH_KEY=%s\n' "$(key)" "$(key)" >> "$dir/orders.env"
fi
[[ -f $dir/orders.env ]] || cat > "$dir/orders.env" <<ENV
DATABASE_URL=postgresql://orders:${ORDERS_DB_PASSWORD}@postgres:5432/orders_db
INTERNAL_TOKEN=$internal
PII_ENC_KEY=$(key)
PII_HASH_KEY=$(key)
ENV

[[ -f $dir/users.env ]] || cat > "$dir/users.env" <<ENV
DATABASE_URL=postgresql://users:${USERS_DB_PASSWORD}@postgres:5432/users_db
INTERNAL_TOKEN=$internal
TOKEN_SIGNING_KEY=$(rand)
ENV

[[ -f $dir/notifications.env ]] || cat > "$dir/notifications.env" <<ENV
INTERNAL_TOKEN=$internal
ENV

echo "local secrets ready in $dir"
