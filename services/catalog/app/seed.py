"""Seed catalogue for Phase 0. Phase 1 moves this into catalog_db.

The brand and products are fictional; prices are realistic for Nairobi
boutique fashion and are whole Kenya shillings.
"""

from __future__ import annotations

from dataclasses import dataclass, field

COLLECTIONS = {
    "evening": "Evening",
    "tailoring": "Tailoring",
    "african-prints": "African Prints",
    "everyday": "Everyday",
    "accessories": "Accessories",
}


@dataclass(frozen=True)
class Product:
    slug: str
    name: str
    collection: str
    price_kes: int
    colour: str
    stock: dict[str, int] = field(default_factory=dict)  # size -> units

    @property
    def sizes(self) -> list[str]:
        return list(self.stock)

    @property
    def in_stock(self) -> bool:
        return any(n > 0 for n in self.stock.values())


PRODUCTS: tuple[Product, ...] = (
    Product(
        "emerald-satin-evening-gown",
        "Emerald Satin Evening Gown",
        "evening",
        14500,
        "Emerald",
        {"S": 2, "M": 3, "L": 1, "XL": 0},
    ),
    Product("ivory-silk-wrap-dress", "Ivory Silk Wrap Dress", "evening", 8500, "Ivory", {"S": 4, "M": 5, "L": 2}),
    Product(
        "charcoal-wool-two-piece-suit",
        "Charcoal Wool Two-Piece Suit",
        "tailoring",
        24000,
        "Charcoal",
        {"46": 2, "48": 3, "50": 2, "52": 1},
    ),
    Product(
        "kitenge-tailored-blazer",
        "Kitenge Tailored Blazer",
        "african-prints",
        6200,
        "Indigo print",
        {"S": 3, "M": 4, "L": 3, "XL": 2},
    ),
    Product(
        "ankara-pleated-midi-skirt",
        "Ankara Pleated Midi Skirt",
        "african-prints",
        4500,
        "Ochre print",
        {"S": 5, "M": 6, "L": 4},
    ),
    Product("white-linen-shirt", "White Linen Shirt", "everyday", 3900, "White", {"S": 8, "M": 10, "L": 7, "XL": 4}),
    Product("camel-trench-coat", "Camel Trench Coat", "everyday", 12800, "Camel", {"S": 0, "M": 0, "L": 0}),
    Product("beaded-evening-clutch", "Beaded Evening Clutch", "accessories", 3200, "Gold", {"One size": 12}),
    Product(
        "leather-ankle-boots",
        "Leather Ankle Boots",
        "accessories",
        9800,
        "Black",
        {"38": 2, "39": 3, "40": 3, "41": 2, "42": 1},
    ),
)

BY_SLUG = {p.slug: p for p in PRODUCTS}
