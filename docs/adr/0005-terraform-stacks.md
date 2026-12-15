# ADR-0005: Terraform as layered stacks with separate state

**Status:** Accepted

## Context
One root module with feature flags couples everything into one state file: every plan touches everything and no layer can be destroyed on its own.

## Decision
Separate root modules in `infra/stacks/`: 10-network, 20-cluster, 30-data, 40-platform, 50-edge, 60-vazi, each with its own S3 state (native lockfile). `make up` applies 10 to 40 in order and `make edge` adds 50 once the storefront's ALB exists; `make down` destroys them in reverse and checks for leftovers such as load balancers and volumes.

## Consequences
* Smaller blast radius, faster plans, and the cluster can be rebuilt without touching the network.
* Outputs passed between stacks become a contract.
