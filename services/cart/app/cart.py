"""Cart rules. Pure functions so they can be tested without a database.

Prices in a cart are a snapshot shown to the shopper; checkout re-reads
them from catalog, so a stale cart can never undercharge.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from elegance_common.money import DELIVERY_FEE_KES, FREE_DELIVERY_FROM_KES, delivery_fee, line_total

MAX_QTY_PER_LINE = 10
MAX_LINES = 20
__all__ = ["DELIVERY_FEE_KES", "FREE_DELIVERY_FROM_KES", "MAX_LINES", "MAX_QTY_PER_LINE", "Cart", "CartError", "Line"]


class CartError(ValueError):
    pass


@dataclass
class Line:
    slug: str
    size: str
    quantity: int
    unit_price_kes: int

    @property
    def total_kes(self) -> int:
        return line_total(self.unit_price_kes, self.quantity)


@dataclass
class Cart:
    lines: list[Line] = field(default_factory=list)

    def add(self, slug: str, size: str, quantity: int, unit_price_kes: int) -> None:
        if quantity < 1:
            raise CartError("quantity must be at least 1")
        for line in self.lines:
            if line.slug == slug and line.size == size:
                if line.quantity + quantity > MAX_QTY_PER_LINE:
                    raise CartError(f"at most {MAX_QTY_PER_LINE} of one item and size")
                line.quantity += quantity
                line.unit_price_kes = unit_price_kes
                return
        if quantity > MAX_QTY_PER_LINE:
            raise CartError(f"at most {MAX_QTY_PER_LINE} of one item and size")
        if len(self.lines) >= MAX_LINES:
            raise CartError(f"at most {MAX_LINES} different items")
        self.lines.append(Line(slug, size, quantity, unit_price_kes))

    def remove(self, slug: str, size: str) -> None:
        self.lines = [ln for ln in self.lines if not (ln.slug == slug and ln.size == size)]

    @property
    def subtotal_kes(self) -> int:
        return sum(ln.total_kes for ln in self.lines)

    @property
    def delivery_kes(self) -> int:
        return delivery_fee(self.subtotal_kes)

    @property
    def total_kes(self) -> int:
        return self.subtotal_kes + self.delivery_kes
