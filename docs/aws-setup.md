# Setting up AWS for Elegance

You do this once. Afterwards it is `make up` to build the platform and `make down` to remove it.

> Use a **personal** AWS account for this project, never an employer's account.

## 1. Tools (WSL2 Ubuntu)

Run everything from **Ubuntu on WSL2**. Not the `docker-desktop` distro: its prompt looks like `/mnt/host/c/...#` and it has none of these tools. In PowerShell, `wsl -l -v` lists your distros; `wsl --install -d Ubuntu-24.04` adds Ubuntu.

Then, inside Ubuntu:

```bash
# basics
sudo apt update && sudo apt install -y make unzip curl git jq python3 python3-venv gnupg lsb-release

# AWS CLI v2 (2.32 or newer, for `aws login`)
cd ~ && curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip \
  && unzip -q awscliv2.zip && sudo ./aws/install && rm -rf aws awscliv2.zip

# Terraform, from HashiCorp's apt repository
wget -qO- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update && sudo apt install -y terraform

# kubectl (about 55 MB; -# shows progress)
curl -fL -# -o kubectl "https://dl.k8s.io/release/$(curl -fsSL https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -m 0755 kubectl /usr/local/bin/kubectl && rm kubectl

# check
aws --version && terraform version && kubectl version --client && make --version | head -1
```

## 2. Region

Everything runs in **N. Virginia (`us-east-1`)**, which every account has enabled by default. Nothing to switch on. Why this Region: [ADR-0013](adr/0013-region-us-east-1.md).

## 3. Sign the CLI in, without access keys

Use your IAM user (not root) and `aws login`. It reuses your console sign-in, MFA included, and gives the CLI short-lived credentials that rotate on their own. No access keys are created or stored.

```bash
aws login --profile elegance --region us-east-1
```

1. The command prints a URL and waits. Copy the **first** `https://us-east-1.signin.aws.amazon.com/...` URL into your Windows browser (where you are signed in to the console) and approve.
2. The browser hands the result back to WSL through `127.0.0.1`; the terminal prints `Updated profile elegance ...`. Nothing to paste back.

Avoid `aws login --remote` from Windows Terminal: its long authorization code gets damaged when pasted, giving "The session token is invalid or expired".

Then:

```bash
aws configure set region us-east-1 --profile elegance
echo 'export AWS_PROFILE=elegance' >> ~/.bashrc && export AWS_PROFILE=elegance
aws sts get-caller-identity --query Arn --output text   # ends in user/<your IAM user>
```

If `aws login` is refused, attach the AWS managed policy **SignInLocalDevelopmentAccess** to your IAM user. Run `aws login` again whenever a later command says the session expired.

If Terraform ever says "No valid credential sources found" while the CLI works, bridge the session with a second profile that every SDK understands, and use it instead:

```bash
aws configure set credential_process "aws configure export-credentials --profile elegance --format process" --profile elegance-tf
aws configure set region us-east-1 --profile elegance-tf
export AWS_PROFILE=elegance-tf
```

## 4. Bootstrap (once)

```bash
make bootstrap ALERT_EMAIL=you@example.com            # budget defaults to 25 USD
make bootstrap ALERT_EMAIL=you@example.com BUDGET_USD=40
```

This creates, in us-east-1:

| Item | Why | Cost while idle |
|------|-----|-----------------|
| KMS key `alias/elegance-platform` | Encrypts the state bucket and alerts topic | about 1 USD a month |
| S3 bucket `elegance-tfstate-<account>-us-east-1` | Terraform state for every stack, versioned and encrypted | cents |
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

Rough on-demand prices in `us-east-1` while the platform is **up** (check the [AWS Pricing Calculator](https://calculator.aws/) before relying on them):

| Item | Approximate |
|------|-------------|
| EKS control plane | 0.10 USD per hour |
| Two t3.medium system nodes | about 0.08 USD per hour |
| NAT gateway (one) | about 0.045 USD per hour, plus data |
| RDS db.t3.micro, single zone | about 0.02 USD per hour |
| Karpenter nodes | Spot prices, only while pods need them |
| WAF web ACL and 4 rules (after `make edge`) | about 9 USD a month, prorated hourly, so about 0.01 USD per hour |
| ALB and CloudFront (after `make edge`) | about 0.03 USD per hour, plus traffic |
| **Total** | **roughly 0.30 to 0.45 USD per hour** (about KSh 40 to 60) |

With the default 25 USD budget, that is around 55 to 80 hours of running time a month. When it is **down**, the cost is close to zero.
