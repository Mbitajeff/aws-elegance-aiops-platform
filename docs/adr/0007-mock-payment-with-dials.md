# ADR-0007: Mock payment with failure dials

**Status:** Accepted

## Context
The store is a sample app; a real payment rail would add credentials and compliance work without teaching anything about the platform. But a platform demo needs realistic failures to observe.

## Decision
Checkout uses a mock provider in `orders`. Three settings in the `payment-dials` ConfigMap make it misbehave on purpose: `MOCK_PAYMENT_LATENCY_MS`, `MOCK_PAYMENT_FAILURE_RATE` and `MOCK_PAYMENT_TIMEOUT_MS`. A decline returns 402; a timeout returns 503. Either way the order is kept as `PAYMENT_FAILED` and the bag stays open, so the shopper can try again. A change to either is a normal Git commit synced by Argo CD, so incidents created this way look exactly like real bad deploys.

## Consequences
* Game days and Vazi's evals can create the same incident every time.
* No card or phone data ever enters the system.
