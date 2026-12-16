# ADR-0010: Kenya-first choices for Regions, data and schedules

**Status:** Region choice superseded by [ADR-0013](0013-region-us-east-1.md) (us-east-1). The edge, time-zone and budget decisions below still apply.

## Context
Elegance is built and operated from Nairobi, and its imagined shoppers are in Kenya. As of December 2026:

* AWS has **no Region in Kenya**. Nairobi has CloudFront edge locations and a Direct Connect location. A Nairobi Local Zone (`af-south-1-nbo-1a`) is announced but not live.
* **Cape Town (`af-south-1`)** is the only full AWS Region in Africa, roughly 40 to 60 ms from Nairobi. It is an opt-in Region and costs more than US Regions.
* `af-south-1` already lists one Local Zone (Lagos, `af-south-1-los-1a`).
* Amazon Bedrock models are offered in `af-south-1`; **Amazon Bedrock AgentCore is not**. Europe (Frankfurt) offers every AgentCore feature.
* Kenya's Data Protection Act 2019 (sections 48 to 50) and the 2021 General Regulations allow personal data to leave Kenya only with appropriate safeguards; the ODPC published cross-border transfer guidance in 2026.

## Decision

| Topic | Choice |
|-------|--------|
| Workload Region | `af-south-1`, three Availability Zones, chosen with an `opt-in-not-required` filter so Local Zones are never picked by accident |
| Shopper edge | CloudFront (Nairobi edge) in front of the ALB, from Phase 3. Its WAF web ACL must live in `us-east-1`, as AWS requires for CloudFront |
| Personal data | Stays in `af-south-1`. RDS storage, the database admin secret and field-level encryption use one customer managed KMS key created in Cape Town and never replicated (`multi_region = false`) |
| Logs | Phone numbers and emails are redacted before logs leave the pod (shared library), so CloudWatch and anything reading it hold no personal data |
| Vazi (Phase 5) | Agent runtime in `eu-central-1` (Frankfurt). It reads only redacted logs, metrics and cluster state, never shopper records, so no personal data leaves Africa |
| Time | Schedules use `Africa/Nairobi` (EAT, UTC+3): the "cluster still running" email at 21:00, RDS backups at 03:00 and maintenance on Sunday at 04:00 EAT |
| Money | AWS bills in USD, so the budget is in USD (default 25 USD, about KSh 3,200), with alerts at 50%, 80%, 100% and on forecast |
| Cost controls | One NAT gateway, Spot-first Karpenter nodes with a CPU cap, an S3 gateway endpoint for image pulls, and `make down` with a leftovers check |
| Future | `10.40.200.0/22` is reserved in the VPC for the Nairobi Local Zone, so it can be added without renumbering |

## Consequences
* The account owner enables `af-south-1` once before the first `make up` ([setup guide](../aws-setup.md)).
* Use a personal AWS account for this project, never an employer's account.
* All shopper data in the demo is fictional; the design still treats it as real personal data.
* When the Nairobi Local Zone opens, revisit: latency-sensitive pods could move there, with data remaining in Cape Town.
