# First deployment to EKS

From an empty AWS account to the shop on `https://<id>.cloudfront.net`. Do [AWS setup](aws-setup.md) steps 1 to 4 first (tools, sign-in, `make bootstrap`).

```mermaid
flowchart TB
    A["1. GitHub settings<br/>(once)"] --> B["2. Publish images<br/>(run workflow)"]
    B --> C["3. Merge the deploy<br/>pull request"]
    C --> D["4. make up<br/>(about 25 min)"]
    D --> E["5. Watch Argo CD<br/>make argocd"]
    E --> F["6. make edge<br/>(CloudFront + WAF)"]
    F --> G["7. Shop, then<br/>make down"]
```

Steps 1 to 3 cost nothing: images sit in ECR. The cluster only exists between steps 4 and 7.

## 1. GitHub settings (once)

In the repository on GitHub, **Settings**:

1. **Secrets and variables → Actions → Variables → New repository variable**: name `AWS_ROLE_ARN`, value from `make bootstrap` (or `terraform -chdir=infra/bootstrap output -raw github_ci_role_arn`). It is not a secret: without the OIDC trust, the ARN is useless.
2. **Actions → General → Workflow permissions**: tick **Allow GitHub Actions to create and approve pull requests**.

If your AWS account already has a GitHub OIDC provider (from another project), bootstrap with `CREATE_GITHUB_OIDC=false make bootstrap ALERT_EMAIL=...`.

## 2. Publish all six images

**Actions → ci → Run workflow** (branch `main`). The run builds, scans, pushes, signs and attaches an SBOM for every service. Later pushes to `main` publish only the services that changed.

## 3. Merge the deploy pull request

The run ends by opening **"deploy: web, catalog, ... at abc1234"**. Review the diff (only image tags in `deploy/k8s/overlays/eks/kustomization.yaml`) and merge it. That merge is what Argo CD will deploy.

## 4. Build the platform

```bash
make up
```

Network, EKS, RDS, then the platform: Karpenter, the load balancer controller, External Secrets, Kyverno and Argo CD. Argo CD starts deploying the shop as soon as it is installed.

## 5. Watch Argo CD

```bash
make argocd        # http://localhost:8081, user admin, password printed
```

What a healthy first sync looks like, in order:

| Wave | What | Healthy when |
|------|------|--------------|
| -3 | `SecretStore` | Ready |
| -2 | `ExternalSecret` x6 | Secrets exist in the `elegance` namespace |
| -1 | `db-init` Job | Completed: one database and login per service on RDS |
| 0 | Deployments, Services, Ingress | Pods ready in 3 zones; Ingress has an ALB address |

```bash
kubectl -n elegance get pods -o wide
kubectl -n elegance get ingress web
```

## 6. CloudFront and WAF

```bash
make edge          # waits for the ALB, then 5 to 15 minutes for CloudFront
```

It prints the shop's address, `https://<id>.cloudfront.net`. Shoppers in Kenya are served from the Nairobi edge.

## 7. Check, then tear down

```bash
curl -fsS https://<id>.cloudfront.net/healthz   # {"status":"ok"} from N. Virginia via the Nairobi edge
# then open the address on your phone: browse, add to bag, check out
make down          # CloudFront, Argo CD app and ALB, Karpenter nodes, then every stack
```

## If something is stuck

| Symptom | Likely cause | Check |
|---------|--------------|-------|
| `make up` hangs after reading the stacks, or Helm "Unable to locate chart ... context deadline exceeded" | The network blocks the Kubernetes API or the chart sites (common on corporate networks; `curl` to the API endpoint fails with exit 35) | Use a home or mobile connection, then run `make up` again: it updates the allowed IP and continues |
| CI: "Not authorized to perform sts:AssumeRoleWithWebIdentity" | The role's trust policy does not match the token's `sub` claim | `gh api /repos/OWNER/REPO/actions/oidc/customization/sub`, then set `github_oidc_subject_prefix` in `infra/bootstrap` and re-run `make bootstrap` |
| CI: publish steps skipped | `AWS_ROLE_ARN` saved as a secret instead of a variable | Settings, Secrets and variables, Actions, **Variables** tab |
| Pods `ImagePullBackOff` with tag `unpublished` | Step 3 not merged yet | `deploy/k8s/overlays/eks/kustomization.yaml` on main |
| Pods rejected: "not signed by Elegance CI" | Image pushed by hand, or not from `main` | Kyverno did its job; publish through CI |
| `ExternalSecret` not ready | Secrets Manager or KMS permission | `kubectl -n elegance describe externalsecret catalog-secrets` |
| `db-init` failing | RDS not reachable, or password mismatch after a rebuild | `kubectl -n elegance logs job/db-init` |
| `make edge` waits forever | Ingress has no ALB | `kubectl -n elegance describe ingress web` |
| CloudFront 502 | ALB has no healthy targets yet | Target group health in the EC2 console |
