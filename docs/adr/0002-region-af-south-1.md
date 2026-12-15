# ADR-0002: Workload in af-south-1 (Cape Town)

**Status:** Accepted; refined by [ADR-0010](0010-kenya-first-regions.md), which records the December 2026 facts (AgentCore runs in Frankfurt).

## Context
Shoppers are in Kenya and there is no AWS region in East Africa. af-south-1 is the closest; it is an opt-in region and Bedrock or AgentCore coverage there may be limited.

## Decision
Run EKS, RDS, EventBridge and SQS in `af-south-1`, with CloudFront in front. Run Vazi's Bedrock and AgentCore pieces in the nearest region that offers them, confirmed at the start of Phase 5. Vazi only reads operational data (logs, metrics, cluster state), never shopper data, so the cross-region call moves no personal data.

## Consequences
* af-south-1 must be enabled on the account before the first `make up`.
* Add-on versions are pinned, since some reach af-south-1 later.
