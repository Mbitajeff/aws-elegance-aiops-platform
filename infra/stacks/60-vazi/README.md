# 60-vazi (Phase 5)

Vazi, the operations agent, is built in Phase 5.

Vazi runs in the same Region as the platform, `us-east-1`, which offers every Amazon
Bedrock AgentCore feature, so there are no cross-Region calls
([ADR-0013](../../../docs/adr/0013-region-us-east-1.md)).

Vazi only reads operational data: redacted logs, metrics and cluster state. It never
reads shopper records.
