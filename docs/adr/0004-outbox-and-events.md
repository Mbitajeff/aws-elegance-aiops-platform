# ADR-0004: Transactional outbox, then EventBridge and SQS

**Status:** Accepted

## Context
When an order is placed, catalog must reduce stock and notifications must tell the shopper. A chain of HTTP calls fails when any hop is slow, and publishing after commit can lose the event if the process crashes in between.

## Decision
Services write events to an `outbox` table in the same transaction as the change. A relay publishes them: by HTTP to `/internal/events` locally, and to an EventBridge bus with one SQS queue and dead-letter queue per consumer on AWS. Consumers record each event id in an `inbox` table, so duplicates do nothing.

## Consequences
* Delivery is at-least-once and may be reordered; consumers are idempotent.
* KEDA can scale consumers on queue depth.
