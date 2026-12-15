"""Wiring shared by every service that owns a database.

``create_db_app`` gives a FastAPI app whose lifespan opens a connection pool
(and runs migrations) from ``DATABASE_URL``, or uses a pool injected by tests.
``InternalClient`` calls another service's internal endpoints with the shared
token, with short timeouts so one slow service cannot stall another.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from psycopg_pool import ConnectionPool

from elegance_common.app import create_app
from elegance_common.db import make_pool, migrate, ping
from elegance_common.events import INTERNAL_HEADER


class DependencyUnavailable(Exception):
    """Another service did not answer in time; callers turn this into a 503."""


def create_db_app(
    service: str,
    migrations: Path,
    *,
    pool: ConnectionPool | None = None,
    on_startup: Callable[[FastAPI], None] | None = None,
) -> FastAPI:
    async def db_ready() -> bool:
        p = getattr(app.state, "pool", None)
        return p is not None and await run_in_threadpool(ping, p)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        owned = pool is None
        if owned:
            url = os.environ["DATABASE_URL"]
            if os.environ.get("MIGRATE_ON_START", "true").lower() == "true":
                await run_in_threadpool(migrate, url, migrations)
            app.state.pool = make_pool(url, name=service, max_size=int(os.environ.get("DB_POOL_MAX", "10")))
        else:
            app.state.pool = pool
        if on_startup:
            on_startup(app)
        yield
        if owned:
            app.state.pool.close()

    app = create_app(service, readiness_checks=[db_ready], lifespan=lifespan)
    return app


def get_pool(request: Request) -> ConnectionPool:
    return request.app.state.pool


class InternalClient:
    def __init__(self, base_url: str, *, token: str | None = None, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token if token is not None else os.environ.get("INTERNAL_TOKEN", "")
        self.client = client or httpx.Client(timeout=httpx.Timeout(2.0, connect=1.0))

    def request(self, method: str, path: str, **kw: Any) -> httpx.Response:
        headers = {INTERNAL_HEADER: self.token, **kw.pop("headers", {})}
        try:
            return self.client.request(method, f"{self.base_url}{path}", headers=headers, **kw)
        except httpx.HTTPError as exc:
            raise DependencyUnavailable(f"{self.base_url}{path}: {exc}") from exc
