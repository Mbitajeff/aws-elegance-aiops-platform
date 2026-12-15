# 60-vazi (Phase 5)

Vazi, the operations agent, is built in Phase 5.

Amazon Bedrock models are offered in Cape Town, but Amazon Bedrock AgentCore is not
(checked December 2026). Vazi's AgentCore runtime and gateway will therefore run in
Europe (Frankfurt), `eu-central-1`, which offers every AgentCore feature.

That is acceptable because Vazi only reads operational data: redacted logs, metrics
and cluster state. It never reads shopper records, so no personal data leaves
af-south-1. See [ADR-0010](../../../docs/adr/0010-kenya-first-regions.md).
