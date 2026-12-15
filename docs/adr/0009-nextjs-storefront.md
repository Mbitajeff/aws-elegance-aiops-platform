# ADR-0009: Next.js storefront, server-rendered

**Status:** Accepted

## Context
Phase 0 had a small Python storefront. A fashion store is judged by how it looks, and the demo needs a storefront that feels like a real premium shop: filters, product pages, a bag and checkout. Most shoppers in Kenya are on phones, often on slow mobile data.

## Decision
The storefront is Next.js (App Router, React server components, TypeScript).

* Pages render on the server. The browser never calls the backend services; the `web` pod does, over the cluster network.
* Changes (add to bag, place order, sign in) are server actions. They work without client JavaScript and need no public API or CORS.
* The bag id and session token live in httpOnly, SameSite=Lax cookies, `Secure` in production.
* Output is `standalone`, so the image carries only the files the server imports. It runs as user 10001 on a read-only filesystem; only `.next/cache` and `/tmp` are writable.
* Fonts (Cormorant Garamond, Jost) are bundled with the app, so no request leaves for a font CDN.
* Products show an SVG illustration until a photo is added ([photos guide](../photos.md)).

## Consequences
* A second language and Dockerfile in the repo, with its own CI job (typecheck, tests, build).
* The browser holds no tokens that scripts can read, which keeps XSS damage small.
* The storefront still renders when a backend is slow or down: it shows a friendly message instead of failing the page.
