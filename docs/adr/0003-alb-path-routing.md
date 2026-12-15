# ADR-0003: ALB path routing instead of a gateway service

**Status:** Superseded in part by [ADR-0012](0012-edge-cloudfront-waf.md): the ALB now routes only to the storefront; the APIs are internal.

## Context
A generic gateway proxy in front of every API call adds a hop, a deployment and a failure point, and does nothing the ALB cannot do.

## Decision
The ALB sends `/` to `web` and `/api/<service>/*` straight to the owning service. Rate limiting lives in WAF; request IDs and logging live in the shared library. `/internal/*` routes are never exposed through the ALB.

## Consequences
* Lower latency and less to run.
* Each service checks auth tokens itself, using the shared library so the rules stay identical.
