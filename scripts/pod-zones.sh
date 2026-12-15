#!/usr/bin/env bash
# Print each pod with its node and zone, then fail if any deployment has all
# of its ready replicas in a single zone. Local twin of the reference
# platform's AZ-spread check.
set -euo pipefail
ns="${1:-elegance}"

declare -A zone_of
while read -r node zone; do zone_of[$node]="$zone"; done < <(
  kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.labels.topology\.kubernetes\.io/zone}{"\n"}{end}'
)

printf "%-34s %-24s %-10s\n" POD NODE ZONE
declare -A zones_by_app replicas_by_app
while read -r pod app node; do
  z="${zone_of[$node]:-none}"
  printf "%-34s %-24s %-10s\n" "$pod" "$node" "$z"
  zones_by_app[$app]+="$z "
  replicas_by_app[$app]=$(( ${replicas_by_app[$app]:-0} + 1 ))
done < <(kubectl -n "$ns" get pods --field-selector=status.phase=Running \
  -o jsonpath='{range .items[*]}{.metadata.name} {.metadata.labels.app\.kubernetes\.io/name} {.spec.nodeName}{"\n"}{end}')

echo
fail=0
for app in "${!zones_by_app[@]}"; do
  distinct=$(tr ' ' '\n' <<<"${zones_by_app[$app]}" | sed '/^$/d' | sort -u | wc -l)
  if (( replicas_by_app[$app] > 1 && distinct < 2 )); then
    echo "FAIL $app: ${replicas_by_app[$app]} replicas all in one zone"; fail=1
  else
    echo "OK   $app: ${replicas_by_app[$app]} replicas across $distinct zone(s)"
  fi
done
exit $fail
