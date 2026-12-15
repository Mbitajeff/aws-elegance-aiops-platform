"""Order confirmation text. Phase 1 sends it when order.placed arrives."""

from __future__ import annotations

from elegance_common.money import format_kes


def order_confirmation(*, first_name: str, order_ref: str, items: int, total_kes: int) -> str:
    noun = "item" if items == 1 else "items"
    return (
        f"Hi {first_name}, thank you for shopping with Elegance. "
        f"Order {order_ref}: {items} {noun}, {format_kes(total_kes)}. "
        "We will message you when it is on its way."
    )
