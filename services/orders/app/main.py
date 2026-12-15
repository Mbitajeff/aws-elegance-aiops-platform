"""orders: checkout and order history, with a mock payment provider you can break on purpose."""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, Request
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, EmailStr, Field

from app import service
from app.mock_payment import Dials, MockPaymentProvider
from app.states import ALLOWED
from elegance_common.pii import PiiCipher
from elegance_common.service import DependencyUnavailable, InternalClient, create_db_app, get_pool

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
Pool = Annotated[ConnectionPool, Depends(get_pool)]


class CheckoutIn(BaseModel):
    cart_id: uuid.UUID
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    phone: str = Field(min_length=9, max_length=20)
    address: str = Field(min_length=3, max_length=200)
    city: str = Field(min_length=2, max_length=60)


def build_app(
    pool: ConnectionPool | None = None,
    *,
    cart: InternalClient | None = None,
    catalog: InternalClient | None = None,
    cipher: PiiCipher | None = None,
    provider: MockPaymentProvider | None = None,
) -> FastAPI:
    def startup(app: FastAPI) -> None:
        app.state.cart = cart or InternalClient(os.environ.get("CART_URL", "http://cart"))
        app.state.catalog = catalog or InternalClient(os.environ.get("CATALOG_URL", "http://catalog"))
        app.state.cipher = cipher or PiiCipher.from_env()
        app.state.provider = provider  # None: read the dials from the environment on every charge

    app = create_db_app("orders", MIGRATIONS, pool=pool, on_startup=startup)

    @app.exception_handler(service.CheckoutError)
    async def _err(_: Request, exc: service.CheckoutError) -> JSONResponse:
        body: dict[str, Any] = {"detail": str(exc)}
        if isinstance(exc, service.Conflict) and exc.problems:
            body["problems"] = exc.problems
        return JSONResponse(body, status_code=exc.status)

    @app.exception_handler(DependencyUnavailable)
    async def _dep(_: Request, exc: DependencyUnavailable) -> JSONResponse:
        return JSONResponse({"detail": "a dependency is unavailable, retry shortly"}, status_code=503)

    @app.get("/api/orders/_meta/state-machine")
    def state_machine() -> dict[str, list[str]]:
        return {src: sorted(dsts) for src, dsts in ALLOWED.items()}

    @app.get("/api/orders/_meta/payment-dials")
    def payment_dials() -> dict[str, float | int]:
        """The current failure dials, so an engineer (or Vazi) can see them."""
        d = Dials.from_env()
        return {"latency_ms": d.latency_ms, "failure_rate": d.failure_rate, "timeout_ms": d.timeout_ms}

    @app.post("/api/orders")
    def place_order(
        body: CheckoutIn,
        request: Request,
        pool: Pool,
        idempotency_key: Annotated[str | None, Header(max_length=100)] = None,
    ) -> JSONResponse:
        s = request.app.state
        order, created = service.place_order(
            pool=pool,
            cart=s.cart,
            catalog=s.catalog,
            cipher=s.cipher,
            provider=s.provider,
            cart_id=str(body.cart_id),
            name=body.name,
            email=body.email,
            phone=body.phone,
            address=body.address,
            city=body.city,
            idempotency_key=idempotency_key,
        )
        return JSONResponse(order, status_code=201 if created else 200)

    @app.get("/api/orders/{order_id}")
    def get_order(order_id: uuid.UUID, request: Request, pool: Pool) -> dict[str, Any]:
        return service.get_order(pool, request.app.state.cipher, str(order_id))

    return app


app = build_app()
