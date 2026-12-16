# infra: Elegance on AWS

Terraform for the platform in **N. Virginia (`us-east-1`)**: the cheapest AWS Region, with every service Elegance needs, Vazi's AgentCore included. Why, and what that trades away: [ADR-0013](../docs/adr/0013-region-us-east-1.md). First-time setup: [docs/aws-setup.md](../docs/aws-setup.md).

```mermaid
flowchart LR
    subgraph KE["Kenya"]
        S["Shoppers (phones)"]
        J["Jeff: make up / make down"]
    end
    subgraph CPT["us-east-1 (N. Virginia)"]
        subgraph VPC["VPC 10.40.0.0/16, 3 zones"]
            PUB["Public subnets: ALB"]
            PRIV["Private subnets: EKS nodes (system + Karpenter Spot)"]
            DB["Database subnets: RDS PostgreSQL (KMS)"]
        end
        CP["EKS control plane (API open to your IP only)"]
        ECR["ECR: signed images"]
        ST["S3 state + SNS alerts + budget"]
        SM["Secrets Manager (KMS)"]
    end
    subgraph EDGE["CloudFront Nairobi edge"]
        CF["CloudFront + WAF"]
    end
    GH["GitHub: CI (OIDC) + repo"]
    VAZI["Vazi agent on AgentCore, Phase 5"]
    S --> CF -->|"only CloudFront may reach the ALB"| PUB --> PRIV --> DB
    J --> CP --> PRIV
    GH -->|"push + cosign"| ECR
    PRIV -->|"Argo CD pulls Git"| GH
    SM -->|"External Secrets"| PRIV
    PRIV -->|"redacted logs and metrics only"| VAZI
```

## Stacks

Each stack has its own state file in the bootstrap bucket, so one layer can be rebuilt without touching the others ([ADR-0005](../docs/adr/0005-terraform-stacks.md)).

| Stack | Creates | Kept by `make down`? |
|-------|---------|----------------------|
| `bootstrap/` | State bucket and alerts topic (platform KMS key), ECR repositories, monthly budget, EBS encryption by default, GitHub OIDC role for CI | Yes (applied once with `make bootstrap`) |
| `stacks/10-network` | VPC over 3 zones (skipping `use1-az3`), one NAT gateway, flow logs, S3 gateway endpoint | No |
| `stacks/20-cluster` | EKS 1.36, system node group, Karpenter IAM and Spot interruption queue, 21:00 EAT reminder | No |
| `stacks/30-data` | KMS key for shopper data, RDS PostgreSQL 17 (TLS only, encrypted, backups at 03:00 EAT), per-service secrets in Secrets Manager | No |
| `stacks/40-platform` | Karpenter (Spot first, 16 vCPU cap), AWS Load Balancer Controller, External Secrets, Kyverno with the signed-images policy, Argo CD and the Elegance app, ALB security group for CloudFront only | No |
| `stacks/50-edge` | CloudFront (PriceClass_200, includes Nairobi) and WAF | No (`make edge`, destroyed first) |
| `stacks/60-vazi` | Phase 5, same Region | Not built yet |

## Commands

| Command | Does |
|---------|------|
| `make bootstrap ALERT_EMAIL=you@x.com` | One-time account setup |
| `make plan` | Show changes for every stack |
| `make up` | Apply 10 to 40 in order, then point kubectl at the cluster; Argo CD starts deploying the shop |
| `make argocd` | Argo CD UI on http://localhost:8081 |
| `make edge` | Wait for the storefront ALB, then apply 50-edge (CloudFront + WAF) |
| `make down` | Destroy 50-edge, remove the Argo CD app, ALB and Karpenter nodes, destroy 40 to 10, then `make leftovers` |
| `make leftovers` | List anything still running (cluster, instances, load balancers, volumes, NAT, IPs, RDS) |
| `make tf-check` | Format check and validate, no AWS access needed (CI runs this too) |

## Security and compliance notes

* No long-lived keys: you sign in with `aws login` (short-lived, MFA), CI uses GitHub OIDC, and pods use EKS Pod Identity.
* Supply chain: images are scanned, signed keyless with cosign and carry an SBOM; Kyverno admits only images signed by CI on main ([ADR-0011](../docs/adr/0011-gitops-and-signed-images.md)).
* Edge: WAF managed rules and a per-IP rate limit; the ALB accepts only CloudFront ([ADR-0012](../docs/adr/0012-edge-cloudfront-waf.md)).
* Scans: CI fails on any HIGH or CRITICAL Terraform finding not explained in [.trivyignore](.trivyignore).
* Encrypted everywhere: S3 state, EBS (by default), RDS, Secrets Manager and Kubernetes Secrets (KMS).
* Kubernetes API: public endpoint limited to your IP, plus private access inside the VPC.
* Audit: EKS API, audit and authenticator logs, and VPC flow logs go to CloudWatch for 30 days.
* Nodes: IMDSv2 only, no SSH (Session Manager instead), replaced weekly by Karpenter.
* Database: private subnets only, reachable only from EKS nodes, TLS enforced, admin password generated and held by RDS in Secrets Manager.
