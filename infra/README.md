# infra: Elegance on AWS

Terraform for the platform in **Cape Town (`af-south-1`)**, the closest full AWS Region to Kenya. Why Cape Town, and what stays where: [ADR-0010](../docs/adr/0010-kenya-first-regions.md). First-time setup: [docs/aws-setup.md](../docs/aws-setup.md).

```mermaid
flowchart LR
    subgraph KE["Kenya"]
        S["Shoppers (phones)"]
        J["Jeff: make up / make down"]
    end
    subgraph CPT["af-south-1 (Cape Town)"]
        subgraph VPC["VPC 10.40.0.0/16, 3 zones"]
            PUB["Public subnets: ALB"]
            PRIV["Private subnets: EKS nodes (system + Karpenter Spot)"]
            DB["Database subnets: RDS PostgreSQL (KMS)"]
        end
        CP["EKS control plane (API open to your IP only)"]
        ECR["ECR images"]
        ST["S3 state + SNS alerts + budget"]
    end
    FRA["eu-central-1 (Frankfurt): Vazi agent, Phase 5"]
    S -->|"CloudFront Nairobi edge (Phase 3)"| PUB --> PRIV --> DB
    J --> CP --> PRIV
    PRIV -->|"redacted logs and metrics only"| FRA
```

## Stacks

Each stack has its own state file in the bootstrap bucket, so one layer can be rebuilt without touching the others ([ADR-0005](../docs/adr/0005-terraform-stacks.md)).

| Stack | Creates | Kept by `make down`? |
|-------|---------|----------------------|
| `bootstrap/` | State bucket, ECR repositories, alerts topic, monthly budget, EBS encryption by default | Yes (applied once with `make bootstrap`) |
| `stacks/10-network` | VPC over 3 zones, one NAT gateway, flow logs, S3 gateway endpoint | No |
| `stacks/20-cluster` | EKS 1.36, system node group, Karpenter IAM and Spot interruption queue, 21:00 EAT reminder | No |
| `stacks/30-data` | KMS key for shopper data, RDS PostgreSQL 17 (TLS only, encrypted, backups at 03:00 EAT) | No |
| `stacks/40-platform` | Karpenter, its NodePool (Spot first, 16 vCPU cap), AWS Load Balancer Controller (Pod Identity) | No |
| `stacks/50-vazi` | Phase 5, in Frankfurt | Not built yet |

## Commands

| Command | Does |
|---------|------|
| `make bootstrap ALERT_EMAIL=you@x.com` | One-time account setup |
| `make plan` | Show changes for every stack |
| `make up` | Apply 10 to 40 in order, then point kubectl at the cluster |
| `make down` | Remove load balancers and Karpenter nodes, destroy 40 to 10, then `make leftovers` |
| `make leftovers` | List anything still running (cluster, instances, load balancers, volumes, NAT, IPs, RDS) |
| `make tf-check` | Format check and validate, no AWS access needed (CI runs this too) |

## Security and compliance notes

* No long-lived keys: you use SSO, and pods use EKS Pod Identity.
* Encrypted everywhere: S3 state, EBS (by default), RDS, Secrets Manager and Kubernetes Secrets (KMS).
* Kubernetes API: public endpoint limited to your IP, plus private access inside the VPC.
* Audit: EKS API, audit and authenticator logs, and VPC flow logs go to CloudWatch for 30 days.
* Nodes: IMDSv2 only, no SSH (Session Manager instead), replaced weekly by Karpenter.
* Database: private subnets only, reachable only from EKS nodes, TLS enforced, admin password generated and held by RDS in Secrets Manager.
