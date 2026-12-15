"""cart: each shopper's cart, priced and stock-checked against catalog."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

from app import service
from app.cart import DELIVERY_FEE_KES, FREE_DELIVERY_FROM_KES, MAX_LINES, MAX_QTY_PER_LINE
from elegance_common.events import Event, require_internal_token
from elegance_common.service import DependencyUnavailable, InternalClient, create_db_app, get_pool

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
Pool = Annotated[ConnectionPool, Depends(get_pool)]


def get_catalog(request: Request) -> InternalClient:
    return request.app.state.catalog


Catalog = Annotated[InternalClient, Depends(get_catalog)]


class LineIn(BaseModel):
    slug: str = Field(min_length=1, max_length=80)
    size: str = Field(min_length=1, max_length=20)
    qty: int = Field(ge=0, le=MAX_QTY_PER_LINE)


def build_app(pool: ConnectionPool | None = None, catalog: InternalClient | None = None) -> FastAPI:
    def startup(app: FastAPI) -> None:
        app.state.catalog = catalog or InternalClient(os.environ.get("CATALOG_URL", "http://catalog"))

    app = create_db_app("cart", MIGRATIONS, pool=pool, on_startup=startup)

    @app.exception_handler(service.NotFound)
    async def _nf(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    @app.exception_handler(service.Gone)
    async def _gone(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=410)

    @app.exception_handler(service.Rejected)
    async def _rej(_, exc):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(DependencyUnavailable)
    async def _dep(_, exc):
        return JSONResponse({"detail": "catalog unavailable, retry shortly"}, status_code=503)

    @app.get("/api/cart/_meta/limits")
    def limits() -> dict[str, int]:
        return {
            "max_qty_per_line": MAX_QTY_PER_LINE,
            "max_lines": MAX_LINES,
            "free_delivery_from_kes": FREE_DELIVERY_FROM_KES,
            "delivery_fee_kes": DELIVERY_FEE_KES,
        }

    @app.post("/api/cart", status_code=201)
    def create(pool: Pool) -> dict[str, Any]:
        return service.view(pool, service.create_cart(pool))

    @app.get("/api/cart/{cart_id}")
    def get_cart(cart_id: uuid.UUID, pool: Pool) -> dict[str, Any]:
        return service.view(pool, str(cart_id))

    @app.post("/api/cart/{cart_id}/items")
    def add_item(cart_id: uuid.UUID, body: LineIn, pool: Pool, catalog: Catalog) -> dict[str, Any]:
        return service.set_quantity(pool, catalog, str(cart_id), body.slug, body.size, max(body.qty, 1), add=True)

    @app.put("/api/cart/{cart_id}/items")
    def set_item(cart_id: uuid.UUID, body: LineIn, pool: Pool, catalog: Catalog) -> dict[str, Any]:
        return service.set_quantity(pool, catalog, str(cart_id), body.slug, body.size, body.qty, add=False)

    @app.post("/internal/events", dependencies=[Depends(require_internal_token)], include_in_schema=False)
    def consume(event: dict[str, Any], pool: Pool) -> dict[str, str]:
        try:
            ev = Event.from_dict(event)
        except (KeyError, ValueError, TypeError):
            return {"result": "malformed"}
        return {"result": service.handle_event(pool, ev)}

    return app


app = build_app()
