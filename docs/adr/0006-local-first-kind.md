# ADR-0006: Local-first on kind, AWS in short bursts

**Status:** Accepted

## Context
An always-on EKS environment is expensive for a personal project, and most platform behaviour can be practised without AWS.

## Decision
Daily work runs on kind with three workers labelled `topology.kubernetes.io/zone` = `kenya-a`, `kenya-b`, `kenya-c`, so zone spreading behaves as on EKS. AWS is brought up for milestones, evidence is captured, and it is destroyed.

## Consequences
* AWS-only behaviour (ALB, Pod Identity, Karpenter, AgentCore) is checked during bursts with a scripted checklist.
* Anyone can run the whole platform for free from the public repo.
