# Elegance: A Fashion Store on Amazon EKS, Operated with an AI Agent

Elegance is a fashion store with every price in Kenya shillings. The store is kept simple on purpose. It is the workload for what this repository is really about: **building, shipping, observing, running and operating a cloud-native platform on AWS from start to finish**, with **Vazi**, an AI agent an on-call engineer can ask "is the cluster healthy?" or "why are there errors?".

> **Status:** Phase 0. Six service skeletons and the platform foundations run on your laptop. See the [roadmap](#roadmap).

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
| `web` | Storefront (server-rendered, fast on 3G) |
| `catalog` | Collections, products, sizes, stock, KSh prices |
| `cart` | Shopper carts; free delivery from KSh 10,000 |
| `orders` | Checkout with a mock payment provider you can make slow or flaky on purpose |
| `users` | Accounts with scrypt-hashed passwords |
| `notifications` | Order confirmations |

## Quick start (local, free)

Prerequisites: Docker, [kind](https://kind.sigs.k8s.io/), kubectl, Python 3.12, make. On Windows use **WSL2** with Docker Desktop's WSL integration.

```bash
python3 -m venv .venv && source .venv/bin/activate
make setup               # dev tools + shared library
make lint test           # ruff + ~100 tests (Postgres tests need TEST_DATABASE_URL, else they skip)
make kind-up             # 1 control plane + 3 workers labelled as zones kenya-a/b/c
make build load deploy   # builds images, generates local secrets, starts Postgres and services
make status              # every pod with its zone; fails if a service sits in one zone
make smoke               # health + one real call per service
make port-forward        # storefront on http://localhost:8080
```

Tear down with `make kind-down`.

## Repository layout

```
.
├── services/              # web, catalog, cart, orders, users, notifications
├── libs/elegance_common/  # logging + redaction, health, money (KSh), Postgres, outbox/inbox events, worker loop
├── docker/                # one hardened Dockerfile for every service
├── deploy/
│   ├── kind/              # local 3-zone cluster
│   └── k8s/               # Kustomize base + local overlay (restricted pods, zone spread, PDBs, Postgres)
├── infra/                 # Terraform stacks (Phase 2)
├── scripts/               # zone-spread check, smoke test, local secrets
└── docs/                  # architecture, ADRs, runbooks
```

## Roadmap

| Phase | Outcome | Status |
|-------|---------|--------|
| 0 | Repo, platform foundations, six service skeletons, CI | Done |
| 1 | Working shop on Postgres with events and payment failure dials | Next |
| 2 | Terraform stacks on AWS (af-south-1), `make up` / `make down` | |
| 3 | GitHub Actions, ECR, Argo CD, signed images | |
| 4 | Prometheus, Grafana, Jaeger, CloudWatch, SLOs | |
| 5 | Vazi on Bedrock AgentCore | |
| 6 | Game day and write-up | |

## Credits

Inspired by Olivier Sims' [aws-boutique-aiops-platform](https://github.com/oliversims/aws-boutique-aiops-platform). Elegance keeps the source fully public, splits services by data ownership, adds signed images, SLOs and a "what changed?" tool, and limits the AI agent to proposing fixes as pull requests.

## Author

**Jeff Mbita**, Cloud Solutions Architect (Cloud Security, AI Infrastructure, Agentic AI Systems), Nairobi, Kenya.

## License

[MIT](LICENSE)
