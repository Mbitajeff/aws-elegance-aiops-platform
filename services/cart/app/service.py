"""Cart use cases on Postgres. Rules (limits, delivery fee) live in app.cart."""

from __future__ import annotations

import uuid
from typing import Any

from psycopg_pool import ConnectionPool

from app.cart import FREE_DELIVERY_FROM_KES, Cart, CartError, Line
from elegance_common.events import Event, claim
from elegance_common.money import format_kes
from elegance_common.service import InternalClient


class NotFound(Exception):
    pass


class Gone(Exception):
    pass


class Rejected(Exception):
    pass


def create_cart(pool: ConnectionPool) -> str:
    cid = str(uuid.uuid4())
    with pool.connection() as conn:
        conn.execute("INSERT INTO cart (id) VALUES (%s)", (cid,))
    return cid


def _load(conn, cart_id: str, *, lock: bool = False) -> tuple[dict, Cart]:
    if lock:
        cart = conn.execute("SELECT * FROM cart WHERE id = %s FOR UPDATE", (cart_id,)).fetchone()
    else:
        cart = conn.execute("SELECT * FROM cart WHERE id = %s", (cart_id,)).fetchone()
    if cart is None:
        raise NotFound("cart not found")
    rows = conn.execute(
        "SELECT * FROM cart_item WHERE cart_id = %s ORDER BY added_at, slug, size", (cart_id,)
    ).fetchall()
    c = Cart([Line(r["slug"], r["size"], r["qty"], r["unit_price_kes"]) for r in rows])
    cart["names"] = {(r["slug"], r["size"]): r["name"] for r in rows}
    return cart, c


def view(pool: ConnectionPool, cart_id: str) -> dict[str, Any]:
    with pool.connection() as conn:
        cart, c = _load(conn, cart_id)
    return render(cart, c)


def render(cart: dict, c: Cart) -> dict[str, Any]:
    lines = [
        {
            "slug": ln.slug,
            "size": ln.size,
            "name": cart["names"].get((ln.slug, ln.size), ln.slug),
            "qty": ln.quantity,
            "unit_price_kes": ln.unit_price_kes,
            "line_total_kes": ln.total_kes,
            "line_total_display": format_kes(ln.total_kes),
        }
        for ln in c.lines
    ]
    return {
        "id": str(cart["id"]),
        "checked_out": cart["checked_out_at"] is not None,
        "lines": lines,
        "item_count": sum(ln.quantity for ln in c.lines),
        "subtotal_kes": c.subtotal_kes,
        "delivery_kes": c.delivery_kes,
        "total_kes": c.total_kes,
        "subtotal_display": format_kes(c.subtotal_kes),
        "delivery_display": format_kes(c.delivery_kes) if c.delivery_kes else "Free",
        "total_display": format_kes(c.total_kes),
        "free_delivery_from_kes": FREE_DELIVERY_FROM_KES,
        "to_free_delivery_kes": max(FREE_DELIVERY_FROM_KES - c.subtotal_kes, 0),
    }


def _quote_one(catalog: InternalClient, slug: str, size: str, qty: int) -> dict[str, Any]:
    r = catalog.request("POST", "/internal/quote", json={"items": [{"slug": slug, "size": size, "qty": qty}]})
    r.raise_for_status()
    q = r.json()[0]
    if not q["ok"]:
        raise Rejected(q["reason"])
    return q


def set_quantity(
    pool: ConnectionPool, catalog: InternalClient, cart_id: str, slug: str, size: str, qty: int, *, add: bool
) -> dict[str, Any]:
    """Add to (add=True) or set (add=False) a line's quantity. qty 0 with add=False removes it."""
    with pool.connection() as conn, conn.transaction():
        cart, c = _load(conn, cart_id, lock=True)
        if cart["checked_out_at"]:
            raise Gone("this cart has been checked out")
        current = next((ln.quantity for ln in c.lines if ln.slug == slug and ln.size == size), 0)
        target = current + qty if add else qty
        if target <= 0:
            conn.execute("DELETE FROM cart_item WHERE cart_id = %s AND slug = %s AND size = %s", (cart_id, slug, size))
            c.remove(slug, size)
            cart["names"].pop((slug, size), None)
        else:
            q = _quote_one(catalog, slug, size, target)  # also enforces stock
            trial = Cart([Line(ln.slug, ln.size, ln.quantity, ln.unit_price_kes) for ln in c.lines])
            trial.remove(slug, size)
            try:
                trial.add(slug, size, target, q["unit_price_kes"])  # enforces per-line and line-count limits
            except CartError as exc:
                raise Rejected(str(exc)) from None
            conn.execute(
                "INSERT INTO cart_item (cart_id, slug, size, qty, name, unit_price_kes) VALUES (%s,%s,%s,%s,%s,%s)"
                " ON CONFLICT (cart_id, slug, size) DO UPDATE SET qty = EXCLUDED.qty, name = EXCLUDED.name,"
                " unit_price_kes = EXCLUDED.unit_price_kes",
                (cart_id, slug, size, target, q["name"], q["unit_price_kes"]),
            )
            cart["names"][(slug, size)] = q["name"]
        conn.execute("UPDATE cart SET updated_at = now() WHERE id = %s", (cart_id,))
        cart, c = _load(conn, cart_id)
    return render(cart, c)


def handle_event(pool: ConnectionPool, event: Event) -> str:
    with pool.connection() as conn, conn.transaction():
        if not claim(conn, event.event_id, "cart"):
            return "duplicate"
        if event.type == "order.placed" and event.payload.get("cart_id"):
            conn.execute(
                "UPDATE cart SET checked_out_at = now() WHERE id = %s AND checked_out_at IS NULL",
                (event.payload["cart_id"],),
            )
            return "checked-out"
    return "ignored"
