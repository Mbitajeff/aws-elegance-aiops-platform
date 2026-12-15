"""catalog: collections, products, sizes, stock and prices in Kenya shillings."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, HTTPException, Query
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

from app import repo
from app.repo import Sort
from elegance_common.events import Event, require_internal_token
from elegance_common.service import create_db_app, get_pool

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
Pool = Annotated[ConnectionPool, Depends(get_pool)]


class QuoteLine(BaseModel):
    slug: str = Field(max_length=80)
    size: str = Field(max_length=20)
    qty: int = Field(ge=1, le=50)


class QuoteIn(BaseModel):
    items: list[QuoteLine] = Field(max_length=50)


def build_app(pool: ConnectionPool | None = None):
    app = create_db_app("catalog", MIGRATIONS, pool=pool)

    @app.get("/api/catalog/collections")
    def collections(pool: Pool) -> list[dict[str, Any]]:
        return repo.collections(pool)

    @app.get("/api/catalog/facets")
    def facets(pool: Pool) -> dict[str, Any]:
        return repo.facets(pool)

    @app.get("/api/catalog/products")
    def products(
        pool: Pool,
        collection: Annotated[str | None, Query(max_length=40)] = None,
        q: Annotated[str | None, Query(max_length=60)] = None,
        size: Annotated[str | None, Query(max_length=20)] = None,
        colour: Annotated[str | None, Query(max_length=40)] = None,
        min_price: Annotated[int | None, Query(ge=0)] = None,
        max_price: Annotated[int | None, Query(ge=0)] = None,
        in_stock_only: bool = False,
        featured: bool = False,
        sort: Sort = "featured",
        limit: Annotated[int, Query(ge=1, le=100)] = 60,
    ) -> list[dict[str, Any]]:
        return repo.list_products(
            pool,
            collection=collection,
            q=q.strip() if q else None,
            size=size,
            colour=colour,
            min_price=min_price,
            max_price=max_price,
            in_stock_only=in_stock_only,
            featured_only=featured,
            sort=sort,
            limit=limit,
        )

    @app.get("/api/catalog/products/{slug}")
    def product(slug: str, pool: Pool) -> dict[str, Any]:
        p = repo.get_product(pool, slug)
        if p is None:
            raise HTTPException(404, "product not found")
        return p

    @app.post("/internal/quote", dependencies=[Depends(require_internal_token)], include_in_schema=False)
    def quote(body: QuoteIn, pool: Pool) -> list[dict[str, Any]]:
        return repo.quote(pool, [i.model_dump() for i in body.items])

    @app.post("/internal/events", dependencies=[Depends(require_internal_token)], include_in_schema=False)
    def consume(event: dict[str, Any], pool: Pool) -> dict[str, str]:
        try:
            ev = Event.from_dict(event)
        except (KeyError, ValueError, TypeError):
            return {"result": "malformed"}
        return {"result": repo.handle_event(pool, ev)}

    return app


app = build_app()
