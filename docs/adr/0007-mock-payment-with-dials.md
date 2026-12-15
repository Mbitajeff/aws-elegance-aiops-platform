# ADR-0007: Mock payment with failure dials

**Status:** Accepted

## Context
The store is a sample app; a real payment rail would add credentials and compliance work without teaching anything about the platform. But a platform demo needs realistic failures to observe.

## Decision
Checkout uses a mock provider in `orders`. Two settings make it misbehave on purpose: `MOCK_PAYMENT_LATENCY_MS` and `MOCK_PAYMENT_FAILURE_RATE`. A change to either is a normal Git commit synced by Argo CD, so incidents created this way look exactly like real bad deploys.

## Consequences
* Game days and Vazi's evals can create the same incident every time.
* No card or phone data ever enters the system.
