# ADR-0008: Vazi reads, and changes nothing except through pull requests

**Status:** Accepted

## Context
An AI agent with write access to a production cluster is a large blast radius: one wrong answer could take the store down.

## Decision
Vazi's tools are read-only: CloudWatch Logs, Prometheus, the EKS API with read-only RBAC, and Argo CD history. Its only write path is `propose_fix`, which opens a pull request on the deploy manifests through a GitHub App scoped to one repository. A human reviews and merges.

## Consequences
* Every Vazi action is visible in Git history.
* Vazi is judged by an eval set of planted incidents (using the payment dials) before any model or prompt change ships.
