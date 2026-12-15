# Local development without Kubernetes

For quick work on the storefront or one service, run everything as plain processes against a local Postgres. Use the kind cluster (`make kind-up build load deploy`) when you want the real platform.

## 1. Postgres

```bash
docker run -d --name elegance-pg -e POSTGRES_PASSWORD=dev -p 5432:5432 postgres:16-alpine
for db in catalog cart orders users; do docker exec elegance-pg createdb -U postgres ${db}_db; done
```

## 2. Shared settings

```bash
export INTERNAL_TOKEN=dev-internal-token
export PII_ENC_KEY=$(python3 -c 'import base64,secrets;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode())')
export PII_HASH_KEY=$(python3 -c 'import base64,secrets;print(base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode())')
export TOKEN_SIGNING_KEY=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')
export CATALOG_URL=http://127.0.0.1:8202 CART_URL=http://127.0.0.1:8203 ORDERS_URL=http://127.0.0.1:8204 USERS_URL=http://127.0.0.1:8205
export EVENT_ROUTES='{"order.placed": ["http://127.0.0.1:8202/internal/events", "http://127.0.0.1:8203/internal/events", "http://127.0.0.1:8206/internal/events"]}'
PG=postgresql://postgres:dev@localhost:5432
```

## 3. Services (one terminal each, from the repo root)

| Service | Command | Port |
|---------|---------|------|
| catalog | `cd services/catalog && DATABASE_URL=$PG/catalog_db uvicorn app.main:app --port 8202` | 8202 |
| cart | `cd services/cart && DATABASE_URL=$PG/cart_db uvicorn app.main:app --port 8203` | 8203 |
| orders | `cd services/orders && DATABASE_URL=$PG/orders_db uvicorn app.main:app --port 8204` | 8204 |
| orders-worker | `cd services/orders && DATABASE_URL=$PG/orders_db python -m app.worker` | none |
| users | `cd services/users && DATABASE_URL=$PG/users_db uvicorn app.main:app --port 8205` | 8205 |
| notifications | `cd services/notifications && uvicorn app.main:app --port 8206` | 8206 |
| web | `make web-dev` | 3000 |

Each service creates its tables on start. Open http://localhost:3000.

## 4. Check it

```bash
E2E_LOCAL=1 python3 scripts/e2e.py
```

## Rehearse a payment incident

```bash
MOCK_PAYMENT_FAILURE_RATE=0.5   # half of payments are declined (402)
MOCK_PAYMENT_LATENCY_MS=4000 MOCK_PAYMENT_TIMEOUT_MS=3000   # every payment times out (503)
```

Set either before starting `orders`. On kind, change the `payment-dials` ConfigMap and restart `orders`.

## Windows notes

Run `make` targets from WSL2. In Git Bash or MSYS2, activate the venv with `source .venv/Scripts/activate`. Session cookies are `Secure` in production builds; browsers allow that on `http://localhost`, but use `localhost` rather than `127.0.0.1` if sign-in does not stick.
