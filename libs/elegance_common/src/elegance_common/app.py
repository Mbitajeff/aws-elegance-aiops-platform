"""FastAPI application factory shared by every Elegance service."""

from __future__ import annotations

import logging
import os
import time
import uuid
from collections.abc import Awaitable, Callable
from contextlib import AbstractAsyncContextManager

from fastapi import FastAPI, Request, Response

from elegance_common.logging import configure_logging, request_id_var

ReadinessCheck = Callable[[], Awaitable[bool]]


def create_app(
    service: str,
    *,
    version: str | None = None,
    readiness_checks: list[ReadinessCheck] | None = None,
    lifespan: Callable[[FastAPI], AbstractAsyncContextManager[None]] | None = None,
) -> FastAPI:
    """Build an app with JSON logging, request IDs and health endpoints.

    * ``/healthz``: liveness. The process is up. Never checks dependencies,
      so a database blip cannot make Kubernetes restart every pod at once.
    * ``/readyz``: readiness. Dependencies answer. Failing this only removes
      the pod from load balancing.
    """
    configure_logging(service, os.getenv("LOG_LEVEL", "INFO"))
    log = logging.getLogger(service)
    version = version or os.getenv("APP_VERSION", "dev")
    checks = readiness_checks or []

    app = FastAPI(title=f"elegance-{service}", version=version, docs_url="/docs", redoc_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
        rid = request.headers.get("x-request-id") or uuid.uuid4().hex
        token = request_id_var.set(rid)
        start = time.perf_counter()
        try:
            response: Response = await call_next(request)
        finally:
            request_id_var.reset(token)
        response.headers["x-request-id"] = rid
        if request.url.path not in ("/healthz", "/readyz"):
            log.info(
                "request",
                extra={
                    "request_id": rid,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": round((time.perf_counter() - start) * 1000, 1),
                },
            )
        return response

    @app.get("/healthz", include_in_schema=False)
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", include_in_schema=False)
    async def readyz(response: Response) -> dict[str, str]:
        for check in checks:
            if not await check():
                response.status_code = 503
                return {"status": "not-ready"}
        return {"status": "ready"}

    @app.get("/version", include_in_schema=False)
    async def get_version() -> dict[str, str]:
        return {"service": service, "version": version}

    return app
