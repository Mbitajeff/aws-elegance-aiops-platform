"""catalog: collections, products, sizes, stock and prices in Kenya shillings."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import HTTPException, Query
from pydantic import BaseModel

from app.seed import BY_SLUG, COLLECTIONS, PRODUCTS, Product
from elegance_common import create_app
from elegance_common.money import format_kes

app = create_app("catalog")


class ProductOut(BaseModel):
    slug: str
    name: str
    collection: str
    price_kes: int
    price_display: str
    colour: str
    sizes: list[str]
    in_stock: bool


class ProductDetailOut(ProductOut):
    stock: dict[str, int]


def _out(p: Product) -> ProductOut:
    return ProductOut(
        slug=p.slug,
        name=p.name,
        collection=p.collection,
        price_kes=p.price_kes,
        price_display=format_kes(p.price_kes),
        colour=p.colour,
        sizes=p.sizes,
        in_stock=p.in_stock,
    )


@app.get("/api/catalog/collections")
async def collections() -> list[dict[str, str | int]]:
    return [
        {"slug": slug, "name": name, "products": sum(p.collection == slug for p in PRODUCTS)}
        for slug, name in COLLECTIONS.items()
    ]


@app.get("/api/catalog/products", response_model=list[ProductOut])
async def products(
    collection: Annotated[str | None, Query(max_length=40)] = None,
    q: Annotated[str | None, Query(max_length=60)] = None,
    sort: Literal["featured", "price_asc", "price_desc"] = "featured",
    in_stock_only: bool = False,
) -> list[ProductOut]:
    if collection and collection not in COLLECTIONS:
        raise HTTPException(404, "unknown collection")
    items = [p for p in PRODUCTS if not collection or p.collection == collection]
    if q:
        needle = q.strip().lower()
        items = [p for p in items if needle in p.name.lower() or needle in p.colour.lower()]
    if in_stock_only:
        items = [p for p in items if p.in_stock]
    if sort != "featured":
        items = sorted(items, key=lambda p: p.price_kes, reverse=sort == "price_desc")
    return [_out(p) for p in items]


@app.get("/api/catalog/products/{slug}", response_model=ProductDetailOut)
async def product(slug: str) -> ProductDetailOut:
    p = BY_SLUG.get(slug)
    if p is None:
        raise HTTPException(404, "product not found")
    return ProductDetailOut(**_out(p).model_dump(), stock=dict(p.stock))
