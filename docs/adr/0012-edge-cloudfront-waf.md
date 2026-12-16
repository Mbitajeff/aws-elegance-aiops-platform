# ADR-0012: CloudFront and WAF in front of the storefront

**Status:** Accepted. Refines [ADR-0003](0003-alb-path-routing.md).

## Context
Shoppers are in Kenya; the shop runs in N. Virginia ([ADR-0013](0013-region-us-east-1.md)). CloudFront has edge locations in Nairobi. Many Kenyan mobile users share public IPs through carrier-grade NAT. There is no custom domain yet.

## Decision
* **Only the storefront is public.** The ALB routes `/` to `web`; the APIs are reached only by the storefront, inside the cluster (ADR-0009). This replaces ADR-0003's `/api/*` routes on the ALB.
* **CloudFront** with `PriceClass_200`, the cheapest class that includes the Nairobi edge. Pages are never cached (they carry cookies); `/_next/static/*` is cached at the edge. All viewer headers, including Host, are forwarded so Next.js server actions pass their origin check. AWS managed security headers are added.
* **WAF** (CloudFront scope, so in `us-east-1`): Amazon IP reputation list, common rule set, known bad inputs, and a per-IP rate limit of 2,000 requests per 5 minutes, deliberately generous for shared mobile IPs.
* **Origin lock-down.** The ALB's security group allows only CloudFront's origin-facing prefix list, so the ALB cannot be reached directly.
* **No domain yet.** Viewers get HTTPS on `*.cloudfront.net`; CloudFront reaches the ALB over HTTP. With a domain, add ACM certificates and switch the origin to HTTPS (recorded in `infra/.trivyignore`).

## Consequences
* The edge stack (`50-edge`) is applied after Argo CD creates the ALB (`make edge`) and destroyed first by `make down`.
* WAF adds a fixed monthly charge, prorated while the stack exists.
