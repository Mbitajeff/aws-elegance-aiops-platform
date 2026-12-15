"""Catalogue queries. Everything the storefront shows comes from here."""

from __future__ import annotations

import logging
from typing import Any, Literal

from psycopg import Connection
from psycopg_pool import ConnectionPool

from elegance_common.events import Event, claim
from elegance_common.money import format_kes

log = logging.getLogger("catalog")
Sort = Literal["featured", "newest", "price_asc", "price_desc", "rating"]

ORDER_BY: dict[str, str] = {
    "featured": "p.featured DESC, p.rating DESC, p.name",
    "newest": "p.created_at DESC, p.name",
    "price_asc": "p.price_kes, p.name",
    "price_desc": "p.price_kes DESC, p.name",
    "rating": "p.rating DESC, p.reviews DESC",
}

SELECT_PRODUCTS = """
SELECT p.*, c.name AS collection_name,
       COALESCE(json_agg(json_build_object('size', s.size, 'units', s.units) ORDER BY s.sort)
                FILTER (WHERE s.size IS NOT NULL), '[]') AS stock_rows
  FROM product p
  JOIN collection c ON c.slug = p.collection
  LEFT JOIN stock s ON s.slug = p.slug
"""


def _shape(row: dict[str, Any], *, detail: bool = False) -> dict[str, Any]:
    stock = {s["size"]: s["units"] for s in row["stock_rows"]}
    out = {
        "slug": row["slug"],
        "name": row["name"],
        "collection": row["collection"],
        "collection_name": row["collection_name"],
        "price_kes": row["price_kes"],
        "price_display": format_kes(row["price_kes"]),
        "compare_at_kes": row["compare_at_kes"],
        "compare_at_display": format_kes(row["compare_at_kes"]) if row["compare_at_kes"] else None,
        "colour": row["colour"],
        "hex": row["hex"],
        "art": row["art"],
        "badge": row["badge"],
        "rating": float(row["rating"]),
        "reviews": row["reviews"],
        "sizes": list(stock),
        "in_stock": any(n > 0 for n in stock.values()),
        "units_left": sum(stock.values()),
    }
    if detail:
        out |= {"description": row["description"], "details": list(row["details"]), "stock": stock}
    return out


def collections(pool: ConnectionPool) -> list[dict[str, Any]]:
    with pool.connection() as conn:
        return conn.execute(
            "SELECT c.slug, c.name, c.blurb, count(p.slug)::int AS products"
            " FROM collection c LEFT JOIN product p ON p.collection = c.slug"
            " GROUP BY c.slug ORDER BY c.sort"
        ).fetchall()


def list_products(
    pool: ConnectionPool,
    *,
    collection: str | None = None,
    q: str | None = None,
    size: str | None = None,
    colour: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    in_stock_only: bool = False,
    featured_only: bool = False,
    sort: Sort = "featured",
    limit: int = 60,
) -> list[dict[str, Any]]:
    where, params = [], []
    if collection:
        where.append("p.collection = %s")
        params.append(collection)
    if q:
        where.append("(p.name ILIKE %s OR p.colour ILIKE %s OR p.description ILIKE %s)")
        params += [f"%{q}%"] * 3
    if colour:
        where.append("p.colour = %s")
        params.append(colour)
    if min_price is not None:
        where.append("p.price_kes >= %s")
        params.append(min_price)
    if max_price is not None:
        where.append("p.price_kes <= %s")
        params.append(max_price)
    if featured_only:
        where.append("p.featured")
    if size:
        where.append("EXISTS (SELECT 1 FROM stock z WHERE z.slug = p.slug AND z.size = %s AND z.units > 0)")
        params.append(size)
    if in_stock_only:
        where.append("EXISTS (SELECT 1 FROM stock z WHERE z.slug = p.slug AND z.units > 0)")
    sql = SELECT_PRODUCTS
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" GROUP BY p.slug, c.name ORDER BY {ORDER_BY[sort]} LIMIT %s"  # sort is a validated literal
    params.append(limit)
    with pool.connection() as conn:
        return [_shape(r) for r in conn.execute(sql, params).fetchall()]


def get_product(pool: ConnectionPool, slug: str) -> dict[str, Any] | None:
    with pool.connection() as conn:
        row = conn.execute(SELECT_PRODUCTS + " WHERE p.slug = %s GROUP BY p.slug, c.name", (slug,)).fetchone()
    return _shape(row, detail=True) if row else None


def facets(pool: ConnectionPool) -> dict[str, Any]:
    with pool.connection() as conn:
        # Letter sizes first (S to XL), then numeric sizes in number order, then "One size".
        sizes = conn.execute(
            "SELECT size FROM stock GROUP BY size ORDER BY"
            " CASE WHEN size IN ('S', 'M', 'L', 'XL') THEN 0 WHEN size ~ '^[0-9]+$' THEN 1 ELSE 2 END,"
            " CASE WHEN size ~ '^[0-9]+$' THEN size::int END, min(sort), size"
        ).fetchall()
        colours = conn.execute("SELECT DISTINCT colour, hex FROM product ORDER BY colour").fetchall()
        prices = conn.execute("SELECT min(price_kes) AS lo, max(price_kes) AS hi FROM product").fetchone()
    return {
        "sizes": [r["size"] for r in sizes],
        "colours": [{"name": r["colour"], "hex": r["hex"]} for r in colours],
        "price_min_kes": prices["lo"],
        "price_max_kes": prices["hi"],
    }


def quote(pool: ConnectionPool, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Current price and availability for (slug, size, qty) lines. Used by cart and orders."""
    out = []
    with pool.connection() as conn:
        for it in items:
            row = conn.execute(
                "SELECT p.name, p.price_kes, s.units FROM product p"
                " LEFT JOIN stock s ON s.slug = p.slug AND s.size = %s WHERE p.slug = %s",
                (it["size"], it["slug"]),
            ).fetchone()
            if row is None or row["units"] is None:
                out.append({**it, "ok": False, "reason": "unknown product or size"})
                continue
            ok = row["units"] >= it["qty"]
            out.append(
                {
                    **it,
                    "name": row["name"],
                    "unit_price_kes": row["price_kes"],
                    "available_units": row["units"],
                    "ok": ok,
                    "reason": None if ok else f"only {row['units']} left",
                }
            )
    return out


def apply_order_placed(conn: Connection, event: Event) -> str:
    """Reduce stock for a paid order. Never goes below zero; a shortfall is logged for a human."""
    for it in event.payload.get("items", []):
        cur = conn.execute(
            "UPDATE stock SET units = units - %s WHERE slug = %s AND size = %s AND units >= %s",
            (it["qty"], it["slug"], it["size"], it["qty"]),
        )
        if cur.rowcount == 0:
            conn.execute("UPDATE stock SET units = 0 WHERE slug = %s AND size = %s", (it["slug"], it["size"]))
            log.error(
                "oversold item, stock set to zero",
                extra={"slug": it["slug"], "size": it["size"], "order_ref": event.payload.get("ref")},
            )
    return "stock-updated"


def handle_event(pool: ConnectionPool, event: Event) -> str:
    with pool.connection() as conn, conn.transaction():
        if not claim(conn, event.event_id, "catalog"):
            return "duplicate"
        if event.type == "order.placed":
            return apply_order_placed(conn, event)
    return "ignored"
