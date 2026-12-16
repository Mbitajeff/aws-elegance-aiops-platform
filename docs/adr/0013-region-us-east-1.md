# ADR-0013: Run in N. Virginia (us-east-1)

**Status:** Accepted (December 2026). Supersedes [ADR-0002](0002-region-af-south-1.md) and the Region choice in [ADR-0010](0010-kenya-first-regions.md).

## Context
ADR-0010 put the workload in Cape Town (`af-south-1`), the closest full AWS Region to Kenya. Before the first real deployment, the owner chose N. Virginia instead. The trade-off, as weighed then:

| | Cape Town (`af-south-1`) | N. Virginia (`us-east-1`) |
|---|---|---|
| Latency from Kenya | about 40 to 60 ms | about 200 ms or more |
| Price | higher; opt-in Region | the cheapest Region |
| Services | no Bedrock AgentCore | every service, AgentCore included |
| Data residency story | shopper data stays in Africa | shopper data is in the US |

## Decision
* **Everything runs in `us-east-1`**: network, EKS, RDS, ECR, Secrets Manager, and in Phase 5 Vazi's AgentCore pieces. One Region, no cross-Region calls.
* Availability Zones are picked automatically, skipping Local Zones and zone ID `use1-az3` (limited capacity; EKS rejects control planes there for many accounts).
* **Kept from ADR-0010:** CloudFront `PriceClass_200` so Kenyan shoppers are served from the Nairobi edge; the WAF rate limit sized for shared mobile IPs; schedules on `Africa/Nairobi` time (the operator is in Kenya); the USD budget; single-Region KMS keys for data.
* **Dropped from ADR-0010:** the Cape Town opt-in step, the reserved range for the Nairobi Local Zone, and Vazi in Frankfurt.

## Consequences
* Pages, bag and checkout make a round trip to the US. CloudFront still caches static files at the Nairobi edge, and HTTP/3 to the edge helps on mobile networks.
* All shopper data in this demo is fictional. For a real Kenyan business, sending personal data to the US is a cross-border transfer under the Kenya Data Protection Act 2019 (sections 48 to 50) and needs documented safeguards. Moving back to `af-south-1` means changing the `region` defaults, `AWS_REGION` in CI and the EKS overlay's registry and Secrets Manager Region.
