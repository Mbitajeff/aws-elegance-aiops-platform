# Elegance: A Fashion Store on Amazon EKS, Operated with an AI Agent

Elegance is a fashion store with every price in Kenya shillings. The store is kept simple on purpose. It is the workload for what this repository is really about: **building, shipping, observing, running and operating a cloud-native platform on AWS from start to finish**, with **Vazi**, an AI agent an on-call engineer can ask "is the cluster healthy?" or "why are there errors?".

> **Status:** Phase 3. CI publishes signed images to ECR with no stored keys, Argo CD deploys the shop to EKS in N. Virginia from Git, Kyverno admits only signed images, and CloudFront serves it from the Nairobi edge behind WAF. See the [roadmap](#roadmap).

Architecture: **[docs/architecture.md](docs/architecture.md)** · Decisions: **[docs/adr/](docs/adr/)** · Visual blueprint: **[Elegance Platform Blueprint](https://claude.ai/artifact/V1MjQt2JiF7hmrRzLqLLjE)**

## The five pillars

| Pillar | Tools |
|--------|-------|
| Infrastructure as code | Terraform: VPC over 3 zones, EKS, ECR, RDS, Karpenter |
| Automated delivery | GitHub Actions builds only changed services; Argo CD deploys through GitOps |
| Observability | Prometheus and Grafana for metrics, Jaeger for traces, CloudWatch for logs |
| Reliability | Pods spread across zones, autoscaling, PodDisruptionBudgets |
| AI for operations | Vazi on Amazon Bedrock AgentCore, with read-only tools and fixes proposed as pull requests |

## Services

| Service | Does |
|---------|------|
| `web` | Next.js storefront: home, shop with filters, product page, bag, checkout, account |
| `catalog` | Collections, products, sizes, stock, KSh prices |
| `cart` | Shopper carts; free delivery from KSh 10,000 |
| `orders` | Checkout with a mock payment provider you can make slow or flaky on purpose; `orders-worker` publishes events |
| `users` | Accounts with scrypt-hashed passwords |
| `notifications` | Order confirmations (phone numbers masked in every log line) |

## Quick start (local, free)

Prerequisites: Docker, [kind](https://kind.sigs.k8s.io/), kubectl, Python 3.12, Node 22, make. (AWS adds the AWS CLI and Terraform.) On Windows use **WSL2** with Docker Desktop's WSL integration.

```bash
python3 -m venv .venv && source .venv/bin/activate
make setup               # dev tools + shared library
make lint test           # ruff + ~120 tests (Postgres tests need TEST_DATABASE_URL, else they skip)
make web-setup web-check # storefront typecheck, tests and production build
make kind-up             # 1 control plane + 3 workers labelled as zones kenya-a/b/c
make build load deploy   # builds images, generates local secrets, starts Postgres and services
make status              # every pod with its zone; fails if a service sits in one zone
make smoke               # health + one real call per service
make e2e                 # browse, bag, checkout, then check the events landed
make port-forward        # storefront on http://localhost:8080
```

Tear down with `make kind-down`.

## On AWS (N. Virginia)

Elegance runs in `us-east-1`: the cheapest Region, with every service it uses in one place; Kenyan shoppers are served from CloudFront's Nairobi edge ([why, and the trade-off](docs/adr/0013-region-us-east-1.md)). Setup takes one evening: [docs/aws-setup.md](docs/aws-setup.md).

```bash
make bootstrap ALERT_EMAIL=you@example.com   # once: state bucket, ECR, alerts, 25 USD budget
make up                                      # about 25 min: VPC, EKS 1.36, RDS, Karpenter, Argo CD
make edge                                    # CloudFront (Nairobi edge) + WAF in front of the shop
make down                                    # destroy, then check nothing is left billing
```

First deployment, step by step: [docs/deploy-eks.md](docs/deploy-eks.md).

Stacks and diagram: [infra/README.md](infra/README.md).

## How a purchase flows

```mermaid
sequenceDiagram
    autonumber
    actor S as Shopper
    participant W as web (Next.js)
    participant C as cart
    participant K as catalog
    participant O as orders
    participant X as orders-worker
    participant N as notifications
    S->>W: Add to bag
    W->>C: POST /api/cart/{id}/items
    C->>K: quote price and stock
    S->>W: Place order
    W->>O: POST /api/orders (idempotency key)
    O->>C: read bag
    O->>K: re-quote
    O->>O: mock payment, then order + outbox row in one transaction
    O-->>W: PAID, ref EL-XXXXXX
    X->>K: order.placed (stock down)
    X->>C: order.placed (bag closed)
    X->>N: order.placed (confirmation)
```

More: [local development](docs/local-dev.md) · [product photos](docs/photos.md) · [credits](docs/CREDITS.md)

## Repository layout

```
.
├── services/              # web (Next.js), catalog, cart, orders (+ worker), users, notifications
├── libs/elegance_common/  # logging + redaction, health, money (KSh), Postgres, outbox/inbox events, worker loop
├── docker/                # hardened Dockerfiles: one for the Python services, one for the storefront
├── deploy/
│   ├── kind/              # local 3-zone cluster
│   └── k8s/               # Kustomize base + local overlay (restricted pods, zone spread, PDBs, Postgres)
├── infra/                 # Terraform: bootstrap + stacks 10-network, 20-cluster, 30-data, 40-platform
├── scripts/               # zone-spread check, smoke and e2e tests, local secrets, infra up/down
└── docs/                  # architecture, ADRs, runbooks
```

## Roadmap

| Phase | Outcome | Status |
|-------|---------|--------|
| 0 | Repo, platform foundations, six service skeletons, CI | Done |
| 1 | Working shop on Postgres with events and payment failure dials | Done |
| 2 | Terraform stacks on AWS (us-east-1), `make up` / `make down` | Done |
| 3 | GitHub Actions to ECR, Argo CD, signed images, CloudFront + WAF | Done |
| 4 | Prometheus, Grafana, Jaeger, CloudWatch, SLOs | Next |
| 5 | Vazi on Bedrock AgentCore | |
| 6 | Game day and write-up | |

## Credits

Inspired by Olivier Sims' [aws-boutique-aiops-platform](https://github.com/oliversims/aws-boutique-aiops-platform). Elegance keeps the source fully public, splits services by data ownership, adds signed images, SLOs and a "what changed?" tool, and limits the AI agent to proposing fixes as pull requests.

## Author

**Jeff Mbita**, Cloud Solutions Architect (Cloud Security, AI Infrastructure, Agentic AI Systems), Nairobi, Kenya.

## License

[MIT](LICENSE)
