# Setting up AWS for Elegance (from Kenya)

You do this once. Afterwards it is `make up` to build the platform and `make down` to remove it.

> Use a **personal** AWS account for this project, never an employer's account.

## 1. Tools

Run everything from **WSL2 (Ubuntu)** on Windows; MSYS2 and Git Bash also work for the `make` targets.

| Tool | Install (Ubuntu / WSL2) | Check |
|------|-------------------------|-------|
| AWS CLI v2 | [AWS CLI install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) | `aws --version` |
| Terraform 1.10+ (or OpenTofu, then `export TF=tofu`) | [Terraform install guide](https://developer.hashicorp.com/terraform/install) | `terraform version` |
| kubectl | [kubectl install guide](https://kubernetes.io/docs/tasks/tools/install-kubectl-linux/) | `kubectl version --client` |

## 2. Turn on the Cape Town Region

Cape Town (`af-south-1`) is an **opt-in** Region: AWS keeps it off until you enable it.

1. Sign in to the AWS console as the account owner or an administrator.
2. Open your account name (top right), then **Account**.
3. Scroll to **AWS Regions**, find **Africa (Cape Town) af-south-1**, and choose **Enable**.
4. Wait until the status shows **Enabled** (usually a few minutes).

From the CLI, an administrator can check it with:

```bash
aws account get-region-opt-status --region-name af-south-1
```

## 3. Credentials

Create an IAM Identity Center (SSO) user with administrator access for this account, then:

```bash
aws configure sso            # once; name the profile "elegance"
export AWS_PROFILE=elegance
aws sso login
aws sts get-caller-identity  # shows your account id
```

Do not create long-lived access keys for your user.

## 4. Bootstrap (once)

```bash
make bootstrap ALERT_EMAIL=you@example.com            # budget defaults to 25 USD
make bootstrap ALERT_EMAIL=you@example.com BUDGET_USD=40
```

This creates, in Cape Town:

| Item | Why | Cost while idle |
|------|-----|-----------------|
| KMS key `alias/elegance-platform` | Encrypts the state bucket and alerts topic | about 1 USD a month |
| S3 bucket `elegance-tfstate-<account>-af-south-1` | Terraform state for every stack, versioned and encrypted | cents |
| Six ECR repositories (`elegance/web`, ...) | Container images, scanned on push | cents per GB |
| SNS topic `elegance-alerts` | Budget and reminder emails | free |
| Budget `elegance-monthly` | Emails at 50%, 80%, 100% and on forecast | free |
| IAM role `elegance-github-ci` + GitHub OIDC provider | Lets CI on main push images, with no stored keys | free |

Then **confirm the subscription** in the "AWS Notification" email. The bootstrap state file stays on your machine in `infra/bootstrap/terraform.tfstate` (git-ignored): keep it.

## 5. Build and remove the platform

For the full first deployment of the shop (GitHub settings, publishing images, Argo CD, CloudFront), follow [deploy-eks.md](deploy-eks.md). The commands below build and remove the platform itself.

```bash
make plan     # optional: see what will be created
make up       # about 20 minutes: network, EKS, RDS, Karpenter, load balancer controller
kubectl get nodes -L topology.kubernetes.io/zone
make down     # removes everything except the bootstrap items, then checks for leftovers
```

`make up` allows the Kubernetes API only from your current public IP. If your IP changes (new network, router restart), run `make up` again to update it.

While the cluster exists, you get an email at **21:00 East Africa Time** every day reminding you it is still running.

## What it costs

Rough on-demand prices in `af-south-1` while the platform is **up** (check the [AWS Pricing Calculator](https://calculator.aws/) before relying on them):

| Item | Approximate |
|------|-------------|
| EKS control plane | 0.10 USD per hour |
| Two t3.medium system nodes | about 0.10 to 0.12 USD per hour |
| NAT gateway (one) | about 0.06 USD per hour, plus data |
| RDS db.t3.micro, single zone | about 0.03 USD per hour |
| Karpenter nodes | Spot prices, only while pods need them |
| WAF web ACL and 4 rules (after `make edge`) | about 9 USD a month, prorated hourly, so about 0.01 USD per hour |
| ALB and CloudFront (after `make edge`) | about 0.03 USD per hour, plus traffic |
| **Total** | **roughly 0.35 to 0.55 USD per hour** (about KSh 45 to 70) |

With the default 25 USD budget, that is around 50 to 80 hours of running time a month. When it is **down**, the cost is close to zero.
