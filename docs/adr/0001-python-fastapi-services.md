# ADR-0001: Python 3.12 and FastAPI for every service

**Status:** Accepted

## Context
Elegance has six small services. Several languages would add toolchains, base images and CVE surface without adding capability.

## Decision
All services use Python 3.12, FastAPI and Uvicorn, sharing one internal library (`libs/elegance_common`) for JSON logging with redaction, health endpoints, money formatting, Postgres access and events. One hardened Dockerfile builds every service: non-root user, read-only root filesystem.

## Consequences
* One toolchain (ruff, pytest) and one base image to patch.
* The Docker build context is the repository root, because each image includes the shared library.
