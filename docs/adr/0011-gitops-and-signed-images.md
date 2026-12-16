# ADR-0011: GitOps with Argo CD, and only signed images run

**Status:** Accepted

## Context
Phase 3 takes the shop from kind to EKS. The pipeline must never hold long-lived AWS keys, must never change the cluster directly, and the cluster must refuse anything the pipeline did not build. The organisation this demo is shaped for works under PCI DSS and SOC 2, where change control and supply-chain evidence matter.

## Decision

```mermaid
flowchart LR
    PR["Pull request"] --> CI["CI: test, build, Trivy scan"]
    CI -->|"main only, OIDC role"| ECR["ECR us-east-1"]
    CI -->|"cosign keyless + SBOM"| SIG["Signature and SBOM in ECR"]
    CI --> DPR["Deploy pull request<br/>(new image tags)"]
    DPR -->|"Jeff merges"| GIT["main: deploy/k8s/overlays/eks"]
    GIT --> ARGO["Argo CD syncs"]
    ARGO --> KY{"Kyverno: signed by<br/>CI on main?"}
    KY -->|yes| RUN["Pods run (pinned to digest)"]
    KY -->|no| DENY["Rejected"]
```

* **No stored keys.** GitHub Actions assumes `elegance-github-ci` through OIDC; only workflows on `main` of this repository can, and the role can only push to the six Elegance repositories. The trust policy matches GitHub's immutable subject (`repo:OWNER@OWNER_ID/REPO@REPO_ID:...`, the default for repositories created after July 2026), so a re-created repository with the same name cannot assume the role.
* **Keyless signing.** Each pushed image is signed with cosign using the workflow's GitHub identity (Sigstore), and an SPDX SBOM is attached as a signed attestation.
* **Deploy by pull request.** CI opens a pull request that changes image tags in `deploy/k8s/overlays/eks`. Merging it is the deployment: an approved, reviewable change in Git history.
* **Argo CD** follows `main`, prunes what was removed and reverts hand edits (self-heal).
* **Kyverno** (`ImageValidatingPolicy`) admits Elegance images in the `elegance` namespace only if signed by `.github/workflows/ci.yml` on `refs/heads/main`, and pins pods to the verified digest.
* **Secrets** stay in Secrets Manager (data KMS key). External Secrets copies them into the namespace; nothing secret is in Git.

## Consequences
* A deployment needs two merges: the code change, then the deploy pull request. That is the audit trail.
* If Sigstore is unreachable, new pods of Elegance images are rejected (fail closed) until it is back.
* The first release is a manual run of the workflow, which publishes all six images.
* Repository setting required: Actions may create pull requests.
