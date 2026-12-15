"""orders: checkout and order history. Phase 0 ships the state machine and mock payment."""

from __future__ import annotations

from fastapi import HTTPException

from app.mock_payment import Dials
from app.states import ALLOWED
from elegance_common import create_app

app = create_app("orders")


@app.get("/api/orders/_meta/state-machine")
async def state_machine() -> dict[str, list[str]]:
    return {src: sorted(dsts) for src, dsts in ALLOWED.items()}


@app.get("/api/orders/_meta/payment-dials")
async def payment_dials() -> dict[str, float | int]:
    """Shows the current failure dials, so an engineer (or Vazi) can see them."""
    d = Dials.from_env()
    return {"latency_ms": d.latency_ms, "failure_rate": d.failure_rate, "timeout_ms": d.timeout_ms}


@app.post("/api/orders", status_code=201)
async def place_order() -> None:
    raise HTTPException(501, "checkout arrives in Phase 1")
