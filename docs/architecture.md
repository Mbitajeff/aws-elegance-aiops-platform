# Elegance: Architecture

Elegance is a fashion store with prices in Kenya shillings. The store is deliberately simple. Its job is to be a realistic workload for the real subject: **how a cloud-native platform on AWS is built, shipped, observed, kept running, and operated with an AI agent.**

Visual version of this document: [Elegance Platform Blueprint](https://claude.ai/artifact/V1MjQt2JiF7hmrRzLqLLjE). Decisions: [docs/adr/](adr/).

## 1. The five pillars

| Pillar | Tools | What Elegance adds beyond a typical reference build |
|--------|-------|------------------------------------------------------|
| Infrastructure as code | Terraform: VPC over 3 zones, EKS, ECR, RDS, Karpenter | Layered stacks with separate state ([ADR-0005](adr/0005-terraform-stacks.md)), `make up` / `make down`, Infracost on pull requests |
| Automated delivery | GitHub Actions, ECR, Argo CD | Only changed services build; images tagged with the git commit, signed with cosign, verified by Kyverno; GitHub OIDC instead of stored keys |
| Observability | Prometheus, Grafana, Jaeger, Fluent Bit to CloudWatch | SLOs with burn-rate alerts that also start a Vazi investigation |
| Reliability | Topology spread, HPA, PodDisruptionBudgets, Karpenter | A recorded game day: lose a zone, break payments, measure recovery |
| AI for operations | Vazi on Bedrock AgentCore | Read-only tools, a "what changed?" tool, fixes proposed as pull requests, an eval set of planted incidents ([ADR-0008](adr/0008-vazi-read-only.md)) |

## 2. Services

![Elegance service architecture](images/architecture-services.png)

| Service | Owns | Responsibility |
|---------|------|----------------|
| `web` | nothing | Next.js storefront ([ADR-0009](adr/0009-nextjs-storefront.md)). Server-rendered, so no API is exposed to the browser; cart and session live in httpOnly cookies |
| `catalog` | `catalog_db` | Collections, products, sizes, stock, prices as whole shillings |
| `cart` | `cart_db` | Each shopper's cart; delivery is free from KSh 10,000, otherwise KSh 350 |
| `orders` | `orders_db` | Checkout with a mock payment provider that has failure dials ([ADR-0007](adr/0007-mock-payment-with-dials.md)). Email and phone stored encrypted (AES-GCM). `orders-worker` relays the outbox |
| `users` | `users_db` | Accounts; scrypt password hashes, 1-hour signed tokens |
| `notifications` | nothing | Reacts to `order.placed` with a confirmation message |

Money is always an integer number of shillings, formatted only at the edge (`KSh 14,500`).

## 3. Request paths

* Shopper: CloudFront (Nairobi edge) + WAF, then an ALB that only CloudFront can reach, then `web`. The APIs are internal: the storefront calls them server-side ([ADR-0012](adr/0012-edge-cloudfront-waf.md)).
* Checkout: `orders` writes the order and an `order.placed` event in one transaction; `orders-worker` delivers it to `catalog` (reduce stock), `cart` (close the bag) and `notifications` ([ADR-0004](adr/0004-outbox-and-events.md)). Each receiver records the event id in an inbox table, so a repeat delivery does nothing.
* Retries are safe: checkout takes an idempotency key, so a double click or a retried request returns the same order.
* Engineer: ALB `elegance-ops`, IP-restricted: Argo CD, Grafana, Jaeger and the Vazi chat.

## 4. Vazi

Vazi ("outfit" in Swahili) answers an on-call engineer's questions from evidence.

| Tool | Reads | Answers |
|------|-------|---------|
| `fetch_logs` | CloudWatch Logs | What a service logged, and when |
| `fetch_metrics` | Prometheus | Error rates, latency, CPU, memory |
| `cluster_health` | EKS API (read-only RBAC) | Nodes, deployments, restarting pods |
| `recent_changes` | Argo CD + GitHub | What was deployed just before things broke |
| `propose_fix` | GitHub | Opens a pull request; never changes the cluster |

Flow: chat UI on EKS (Pod Identity) → AgentCore Runtime → AgentCore Gateway → one Lambda per tool.

## 5. Where it runs

* **Locally** (Phases 0, 1, parts of 3): kind with three workers labelled as zones `kenya-a/b/c`, Postgres in the cluster, secrets from `make secrets` ([ADR-0006](adr/0006-local-first-kind.md)).
* **AWS** (bursts): everything in `us-east-1` (N. Virginia), Vazi included; Kenyan shoppers reach it through CloudFront's Nairobi edge ([ADR-0013](adr/0013-region-us-east-1.md)). Terraform stacks and `make up` / `make down`: [infra/README.md](../infra/README.md).

## 6. Phases

| Phase | Outcome | Evidence |
|-------|---------|----------|
| 0 (done) | Repo, platform pieces from Safiri, six service skeletons, CI | Tests pass; pods spread over 3 local zones |
| 1 (done) | Working shop: Next.js storefront; catalog, cart, orders, users on Postgres; events; payment dials | `make e2e` passes on kind in CI: browse to order in KSh, stock and bag updated by events |
| 2 (done) | Terraform: bootstrap, network, EKS + Karpenter, RDS, load balancer controller; `make up` / `make down` | CI validates and lints every stack; first `make up` is checked with `kubectl get nodes` across 3 zones and `make leftovers` after `make down` |
| 3 (this commit set) | GitHub OIDC to ECR, cosign keyless signing and SBOM, deploy pull requests, Argo CD, Kyverno, External Secrets, CloudFront + WAF | Only changed services build; an unsigned image is refused; the shop loads from `*.cloudfront.net` ([ADR-0011](adr/0011-gitops-and-signed-images.md)) |
| 4 | Prometheus, Grafana, Jaeger, CloudWatch, SLOs | Dashboards and traces under load |
| 5 | Vazi with tools, chat UI, fix PRs, evals | A planted incident diagnosed correctly |
| 6 | Game day and write-up | Blog post and evidence |
