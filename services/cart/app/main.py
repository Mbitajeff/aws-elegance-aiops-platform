"""cart: each shopper's cart. Phase 0 ships the rules; storage arrives in Phase 1."""

from __future__ import annotations

from fastapi import HTTPException

from app.cart import DELIVERY_FEE_KES, FREE_DELIVERY_FROM_KES, MAX_LINES, MAX_QTY_PER_LINE
from elegance_common import create_app

app = create_app("cart")


@app.get("/api/cart/_meta/limits")
async def limits() -> dict[str, int]:
    return {
        "max_qty_per_line": MAX_QTY_PER_LINE,
        "max_lines": MAX_LINES,
        "free_delivery_from_kes": FREE_DELIVERY_FROM_KES,
        "delivery_fee_kes": DELIVERY_FEE_KES,
    }


@app.post("/api/cart/items", status_code=201)
async def add_item() -> None:
    raise HTTPException(501, "cart storage arrives in Phase 1")
