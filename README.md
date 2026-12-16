# Elegance: a Kenyan fashion store on Amazon EKS, run like production

[![ci](https://github.com/Mbitajeff/aws-elegance-aiops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/Mbitajeff/aws-elegance-aiops-platform/actions/workflows/ci.yml)
![Terraform](https://img.shields.io/badge/Terraform-1.17-7B42BC?logo=terraform&logoColor=white)
![Amazon EKS](https://img.shields.io/badge/Amazon%20EKS-1.36-FF9900?logo=amazoneks&logoColor=white)
![Argo CD](https://img.shields.io/badge/GitOps-Argo%20CD-EF7B4D?logo=argo&logoColor=white)
![Signed images](https://img.shields.io/badge/images-cosign%20signed-2E7D32)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Elegance is a fashion store with every price in Kenya shillings. The store is the workload; the subject is the platform around it: **building, shipping, securing, observing and operating a cloud-native system on AWS from start to finish**, ending with **Vazi**, an AI agent an on-call engineer can ask "is the cluster healthy?" or "why are there errors?".

![Elegance platform on AWS: CI with GitHub Actions, GitOps with Argo CD, EKS across 3 Availability Zones, RDS, CloudFront and WAF](docs/images/architecture-platform.png)

> **Status:** Phases 0 to 3 built. CI tests, scans, signs and publishes images with no stored keys; Argo CD deploys from Git; Kyverno admits only signed images; Terraform builds the whole AWS platform with one command. First AWS run on 16 December 2026: network, EKS, RDS and signed images in ECR verified ([evidence](#evidence-from-a-real-deployment)). Next: observability (Phase 4), then Vazi (Phase 5).

## What this project demonstrates

| Capability | How it is done here | Proof |
|------------|---------------------|-------|
| Infrastructure as code | Terraform in layered stacks with separate state: network, cluster, data, platform, edge. `make up` builds it all, `make down` removes it and checks nothing is left billing | [03](#evidence-from-a-real-deployment), [04](#evidence-from-a-real-deployment), [07](#evidence-from-a-real-deployment) |
| Automated delivery | GitHub Actions builds only changed services; a merged deploy pull request is the release; Argo CD syncs the cluster to Git | [01](#evidence-from-a-real-deployment), [02](#evidence-from-a-real-deployment) |
| Supply-chain security | Trivy scans, cosign keyless signatures and SBOMs, Kyverno refuses unsigned images, immutable ECR tags | [01](#evidence-from-a-real-deployment), [06](#evidence-from-a-real-deployment) |
| No long-lived keys | `aws login` for people, GitHub OIDC (immutable subject) for CI, EKS Pod Identity for pods, Secrets Manager + KMS for app secrets | [ADR-0011](docs/adr/0011-gitops-and-signed-images.md) |
| Reliability | 3 Availability Zones, topology spread, PodDisruptionBudgets, Karpenter Spot nodes, transactional outbox, idempotent checkout | [e2e on kind in every CI run](https://github.com/Mbitajeff/aws-elegance-aiops-platform/actions/workflows/ci.yml) |
| Edge for Kenya | CloudFront with the Nairobi edge, WAF with a rate limit sized for shared mobile IPs, origin reachable only from CloudFront | [ADR-0012](docs/adr/0012-edge-cloudfront-waf.md) |
| Cost control | 25 USD budget alerts, a 21:00 East Africa Time "still running" email, one NAT gateway, Spot first, a 16 vCPU cap | [AWS setup](docs/aws-setup.md#what-it-costs) |
| AI for operations | Vazi on Amazon Bedrock AgentCore with read-only tools; fixes proposed as pull requests | Phase 5 |

## The shop

| Home | Shop with filters | Product |
|------|-------------------|---------|
| ![Home](docs/images/storefront-home.jpg) | ![Shop](docs/images/storefront-shop.jpg) | ![Product](docs/images/storefront-product.jpg) |

| Checkout | Confirmation | Phone |
|----------|--------------|-------|
| ![Checkout](docs/images/storefront-checkout.jpg) | ![Confirmation](docs/images/storefront-confirmation.jpg) | <img src="docs/images/storefront-mobile.jpg" alt="Phone" width="180"> |

Next.js storefront over six services: `catalog`, `cart`, `orders` (mock payments with failure dials), `users`, `notifications` and an `orders-worker` that delivers `order.placed` events through a transactional outbox. Products are drawn as illustrations; the brand and products are fictional.

## Inside the store

Seven workloads, four databases, one event. The browser only ever talks to the storefront; checkout writes the order and an `order.placed` event in one transaction, and a worker delivers it.

![Elegance services: storefront, catalog, cart, orders, orders-worker, users and notifications, each with its own PostgreSQL database](docs/images/architecture-services.png)

## Evidence from a real deployment

Captured during the first AWS run, 16 December 2026, in `us-east-1`.

| | |
|---|---|
| **01 · CI publishes signed images.** Tests, scans, builds six images, signs them and opens the deploy pull request. ![CI run](docs/evidence/01-ci-publish-run.jpg) | **02 · The release is a pull request.** CI changes only image tags, pinned to the commit; merging it is the deployment. ![Deploy pull request](docs/evidence/02-deploy-pull-request.jpg) |
| **03 · Network over 3 zones.** Public, private, control-plane and database subnets in each zone; one NAT gateway; S3 endpoint. ![VPC resource map](docs/evidence/03-vpc-resource-map.jpg) | **04 · EKS 1.36, healthy.** Two system nodes, five add-ons, zero health issues. ![EKS cluster](docs/evidence/04-eks-cluster.jpg) |
| **05 · Private registry.** Six repositories, immutable tags, encrypted. ![ECR repositories](docs/evidence/05-ecr-repositories.jpg) | **06 · Signature and SBOM beside each image.** The two "Other" artifacts are the cosign signature and the SPDX SBOM attestation. ![Signed image](docs/evidence/06-ecr-signed-image.jpg) |
| **07 · Database.** RDS PostgreSQL 17, no internet access, IAM authentication on. ![RDS](docs/evidence/07-rds-postgres.jpg) | **Next run:** Argo CD synced, pods across zones, Kyverno rejecting an unsigned image, the shop on CloudFront, and `make down` ending with nothing left running. |

## How a release reaches production

```mermaid
flowchart LR
    A["Push to main"] --> B["CI: test, scan,<br/>build changed services"]
    B --> C["Push to ECR<br/>cosign sign + SBOM"]
    C --> D["Deploy pull request<br/>(new image tags)"]
    D -->|"merge"| E["Argo CD syncs"]
    E --> F{"Kyverno:<br/>signed by CI?"}
    F -->|yes| G["Pods run,<br/>pinned to digest"]
    F -->|no| H["Rejected"]
```

## Run it

<details>
<summary><b>Locally on kind (free)</b></summary>

Prerequisites: Docker, [kind](https://kind.sigs.k8s.io/), kubectl, Python 3.12, Node 22, make. On Windows use WSL2 Ubuntu.

```bash
python3 -m venv .venv && source .venv/bin/activate
make setup               # dev tools + shared library
make lint test           # ruff + about 120 tests
make web-setup web-check # storefront typecheck, tests and production build
make kind-up             # 1 control plane + 3 workers labelled as zones kenya-a/b/c
make build load deploy   # images, local secrets, Postgres and the services
make smoke e2e           # health checks, then browse, bag, checkout and event checks
make port-forward        # storefront on http://localhost:8080
make kind-down
```

</details>

<details>
<summary><b>On AWS (about 0.30 to 0.45 USD an hour while up)</b></summary>

Setup guide: [docs/aws-setup.md](docs/aws-setup.md). First deployment, step by step: [docs/deploy-eks.md](docs/deploy-eks.md). Stacks: [infra/README.md](infra/README.md).

```bash
make bootstrap ALERT_EMAIL=you@example.com   # once: state, ECR, CI role, alerts, 25 USD budget
make up                                      # about 25 min: VPC, EKS, RDS, Karpenter, Argo CD
make argocd                                  # watch the shop deploy
make edge                                    # CloudFront (Nairobi edge) + WAF
make down                                    # destroy, then check nothing is left billing
```

The Kubernetes API is open only to your current IP. Some corporate networks block it; use a home or mobile connection.

</details>

<details>
<summary><b>Repository layout</b></summary>

```
.
├── services/              # web (Next.js), catalog, cart, orders (+ worker), users, notifications
├── libs/elegance_common/  # logging + redaction, money (KSh), Postgres, outbox/inbox events, worker loop
├── docker/                # hardened Dockerfiles: Python services and the storefront
├── deploy/k8s/            # Kustomize base, local overlay (kind) and EKS overlay (Argo CD)
├── infra/                 # Terraform: bootstrap + stacks 10-network ... 50-edge
├── scripts/               # infra up/down, smoke and e2e tests, zone-spread check
└── docs/                  # architecture, ADRs, runbooks, evidence
```

</details>

## Design decisions

Every significant choice is recorded as an ADR in [docs/adr/](docs/adr/), for example: [outbox and events](docs/adr/0004-outbox-and-events.md), [layered Terraform stacks](docs/adr/0005-terraform-stacks.md), [mock payments with failure dials](docs/adr/0007-mock-payment-with-dials.md), [Vazi read-only](docs/adr/0008-vazi-read-only.md), [Next.js storefront](docs/adr/0009-nextjs-storefront.md), [GitOps and signed images](docs/adr/0011-gitops-and-signed-images.md), [CloudFront and WAF](docs/adr/0012-edge-cloudfront-waf.md), [running in us-east-1](docs/adr/0013-region-us-east-1.md). Architecture overview: [docs/architecture.md](docs/architecture.md).

## Roadmap

| Phase | Outcome | Status |
|-------|---------|--------|
| 0 | Repository, platform foundations, six service skeletons, CI | Done |
| 1 | Working shop on Postgres with events and payment failure dials | Done |
| 2 | Terraform stacks on AWS, `make up` / `make down` | Done |
| 3 | OIDC publishing, signed images, deploy pull requests, Argo CD, Kyverno, CloudFront + WAF | Done; first AWS run in progress |
| 4 | Prometheus, Grafana, Jaeger, CloudWatch, SLOs and burn-rate alerts | Next |
| 5 | Vazi on Bedrock AgentCore | |
| 6 | Game day and write-up | |

## Credits

Inspired by Olivier Sims' [aws-boutique-aiops-platform](https://github.com/oliversims/aws-boutique-aiops-platform). Elegance keeps the source fully public, splits services by data ownership, adds signed images, deploy pull requests and SLOs, and limits the AI agent to proposing fixes as pull requests. Fonts and image credits: [docs/CREDITS.md](docs/CREDITS.md).

## Author

**Jeff Mbita**, Cloud Solutions Architect (Cloud Security, AI Infrastructure, Agentic AI Systems), Nairobi, Kenya.

[LinkedIn](https://www.linkedin.com/in/jeff-mbita-a91672241/) · [Medium](https://medium.com/@jeffmbita69) · [GitHub](https://github.com/Mbitajeff)

## License

[MIT](LICENSE)
