#!/usr/bin/env bash
# Port-forward each service in turn and check health plus one real endpoint.
set -euo pipefail
ns=elegance port=18080

check() {
  local svc=$1 path=$2
  kubectl -n "$ns" port-forward "svc/$svc" "$port:80" >/dev/null 2>&1 &
  local pf=$!
  trap 'kill $pf 2>/dev/null || true' RETURN
  for _ in $(seq 20); do curl -sf "localhost:$port/healthz" >/dev/null && break; sleep 0.3; done
  curl -sf "localhost:$port/readyz" >/dev/null
  curl -sf "localhost:$port$path" >/dev/null
  echo "OK   $svc $path"
}

check web "/"
check catalog "/api/catalog/products"
check cart "/api/cart/_meta/limits"
check orders "/api/orders/_meta/state-machine"
check users "/version"
check notifications "/version"

# orders-worker has no HTTP port; check that its replicas are up.
ready=$(kubectl -n "$ns" get deploy orders-worker -o jsonpath='{.status.readyReplicas}')
[[ ${ready:-0} -ge 1 ]] || { echo "FAIL orders-worker has no ready replicas"; exit 1; }
echo "OK   orders-worker ($ready ready)"
