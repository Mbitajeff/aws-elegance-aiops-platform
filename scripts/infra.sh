#!/usr/bin/env bash
# Elegance on AWS: bootstrap, up, down, plan, leftovers, kubeconfig.
# Run through make (make up, make down ...). Needs: aws CLI v2, terraform (or
# TF=tofu), kubectl, curl. Uses whatever AWS credentials your shell has
# (AWS_PROFILE, SSO or environment variables).
set -euo pipefail

cmd=${1:-help}
TF=${TF:-terraform}
REGION=${AWS_REGION:-af-south-1}
PROJECT=${PROJECT:-elegance}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
STACKS=(10-network 20-cluster 30-data 40-platform)

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!!  %s\033[0m\n' "$*"; }
die() { printf '\033[1;31mxx  %s\033[0m\n' "$*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing tool: $1 (see docs/aws-setup.md)"; }

account() { aws sts get-caller-identity --query Account --output text; }
bucket() { echo "${PROJECT}-tfstate-$(account)-${REGION}"; }

# Cape Town is an opt-in Region: it must be switched on once per account.
check_region() {
  local status
  status=$(aws account get-region-opt-status --region-name "$REGION" \
    --query RegionOptStatus --output text 2>/dev/null || echo UNKNOWN)
  case $status in
    ENABLED | ENABLED_BY_DEFAULT) ;;
    UNKNOWN) warn "could not check whether $REGION is enabled; continuing" ;;
    *) die "$REGION is $status on this account. Enable it first: docs/aws-setup.md, step 2." ;;
  esac
}

# The Kubernetes API is only reachable from your current public IP.
admin_cidrs() {
  if [[ -n ${ADMIN_CIDRS:-} ]]; then
    echo "$ADMIN_CIDRS"
    return
  fi
  local ip
  ip=$(curl -fsS --max-time 5 https://checkip.amazonaws.com | tr -d '[:space:]') ||
    die "could not detect your public IP; set ADMIN_CIDRS='[\"x.x.x.x/32\"]'"
  echo "[\"${ip}/32\"]"
}

stack_init() {
  local s=$1 b=$2
  (cd "$ROOT/infra/stacks/$s" && $TF init -input=false -reconfigure \
    -backend-config="bucket=$b" \
    -backend-config="key=stacks/$s.tfstate" \
    -backend-config="region=$REGION" \
    -backend-config="use_lockfile=true" \
    -backend-config="encrypt=true" >/dev/null)
}

# Sets B (state bucket) and exports the TF_VAR_* every stack needs.
common_env() {
  need aws
  need "$TF"
  aws sts get-caller-identity >/dev/null || die "no AWS credentials in this shell (try: aws sso login)"
  check_region
  local b
  b=$(bucket)
  aws s3api head-bucket --bucket "$b" --region "$REGION" 2>/dev/null ||
    die "state bucket $b not found: run 'make bootstrap ALERT_EMAIL=you@example.com' first"
  export TF_VAR_state_bucket=$b TF_VAR_region=$REGION
  TF_VAR_admin_cidrs=$(admin_cidrs)
  export TF_VAR_admin_cidrs
  B=$b
}

# AUTO_APPROVE=1 skips Terraform's "yes" prompts (used by CI-style runs).
APPROVE=()
[[ ${AUTO_APPROVE:-0} == 1 ]] && APPROVE=(-auto-approve)

kubeconfig() {
  need kubectl
  aws eks update-kubeconfig --region "$REGION" --name "$PROJECT" >/dev/null
  echo "kubectl now points at $PROJECT in $REGION"
}

cluster_exists() { aws eks describe-cluster --region "$REGION" --name "$PROJECT" >/dev/null 2>&1; }

case $cmd in
  bootstrap)
    need aws
    need "$TF"
    [[ -n ${ALERT_EMAIL:-} ]] || die "usage: make bootstrap ALERT_EMAIL=you@example.com"
    check_region
    say "Bootstrap: state bucket, ECR repositories, alerts topic, budget (${BUDGET_USD:-25} USD)"
    cd "$ROOT/infra/bootstrap"
    $TF init -input=false >/dev/null
    $TF apply -input=false ${APPROVE[@]+"${APPROVE[@]}"} \
      -var "region=$REGION" -var "alert_email=$ALERT_EMAIL" -var "monthly_budget_usd=${BUDGET_USD:-25}"
    say "Check $ALERT_EMAIL and click 'Confirm subscription' in the AWS Notifications email."
    ;;

  plan)
    common_env
    b=$B
    for s in "${STACKS[@]}"; do
      say "plan $s"
      stack_init "$s" "$b"
      (cd "$ROOT/infra/stacks/$s" && $TF plan -input=false) ||
        warn "$s plan failed (later stacks need earlier ones applied)"
    done
    ;;

  up)
    common_env
    b=$B
    start=$(date +%s)
    for s in "${STACKS[@]}"; do
      say "apply $s"
      stack_init "$s" "$b"
      (cd "$ROOT/infra/stacks/$s" && $TF apply -input=false ${APPROVE[@]+"${APPROVE[@]}"})
      [[ $s == 20-cluster ]] && kubeconfig
    done
    say "Elegance platform is up in $REGION ($(( ($(date +%s) - start) / 60 )) min)"
    kubectl get nodes -L topology.kubernetes.io/zone,karpenter.sh/capacity-type
    warn "It costs money while it runs. Run 'make down' when you are done."
    ;;

  down)
    common_env
    b=$B
    if [[ ${AUTO_APPROVE:-0} != 1 ]]; then
      read -r -p "Type '$PROJECT' to destroy the platform in $REGION: " answer
      [[ $answer == "$PROJECT" ]] || die "cancelled"
    fi
    if cluster_exists; then
      kubeconfig
      say "Removing load balancers and Karpenter nodes before the cluster goes"
      kubectl delete ingress --all --all-namespaces --ignore-not-found --wait=true || true
      kubectl get svc --all-namespaces -o jsonpath='{range .items[?(@.spec.type=="LoadBalancer")]}{.metadata.namespace}{" "}{.metadata.name}{"\n"}{end}' |
        while read -r ns name; do [[ -n $ns ]] && kubectl -n "$ns" delete svc "$name" --wait=true; done || true
      kubectl delete nodepools --all --ignore-not-found || true
      for _ in $(seq 60); do
        n=$(kubectl get nodes -l karpenter.sh/nodepool --no-headers 2>/dev/null | wc -l | tr -d ' ')
        [[ $n == 0 ]] && break
        echo "  waiting for $n Karpenter node(s) to drain..."
        sleep 5
      done
    fi
    for (( i=${#STACKS[@]}-1; i>=0; i-- )); do
      s=${STACKS[$i]}
      say "destroy $s"
      stack_init "$s" "$b"
      (cd "$ROOT/infra/stacks/$s" && $TF destroy -input=false ${APPROVE[@]+"${APPROVE[@]}"})
    done
    "$0" leftovers
    ;;

  leftovers)
    need aws
    say "Checking $REGION for anything still running (and billing)"
    found=0
    check() {
      local what=$1 out=$2
      if [[ -n $out && $out != "None" ]]; then
        warn "$what: $out"
        found=1
      else
        echo "  ok  no $what"
      fi
    }
    check "EKS cluster" "$(aws eks list-clusters --region "$REGION" --query "clusters[?@=='$PROJECT']" --output text)"
    check "EC2 instances" "$(aws ec2 describe-instances --region "$REGION" \
      --filters "Name=tag-key,Values=kubernetes.io/cluster/$PROJECT" "Name=instance-state-name,Values=pending,running,stopping,stopped" \
      --query 'Reservations[].Instances[].InstanceId' --output text)"
    check "load balancers" "$(aws resourcegroupstaggingapi get-resources --region "$REGION" \
      --tag-filters "Key=elbv2.k8s.aws/cluster,Values=$PROJECT" --resource-type-filters elasticloadbalancing:loadbalancer \
      --query 'ResourceTagMappingList[].ResourceARN' --output text)"
    check "EBS volumes" "$(aws ec2 describe-volumes --region "$REGION" \
      --filters "Name=tag-key,Values=kubernetes.io/cluster/$PROJECT" --query 'Volumes[].VolumeId' --output text)"
    check "NAT gateways" "$(aws ec2 describe-nat-gateways --region "$REGION" \
      --filter "Name=tag:Project,Values=$PROJECT" "Name=state,Values=pending,available" --query 'NatGateways[].NatGatewayId' --output text)"
    check "Elastic IPs" "$(aws ec2 describe-addresses --region "$REGION" \
      --filters "Name=tag:Project,Values=$PROJECT" --query 'Addresses[].PublicIp' --output text)"
    check "RDS instances" "$(aws rds describe-db-instances --region "$REGION" \
      --query "DBInstances[?DBInstanceIdentifier=='$PROJECT'].DBInstanceStatus" --output text)"
    if [[ $found == 1 ]]; then
      die "something is still running: delete it, or run 'make down' again"
    fi
    say "Nothing left running. (Bootstrap items stay: state bucket, ECR, alerts topic, budget; they cost nothing while idle.)"
    ;;

  kubeconfig)
    need aws
    kubeconfig
    ;;

  *)
    echo "usage: $0 {bootstrap|plan|up|down|leftovers|kubeconfig}"
    exit 2
    ;;
esac
