"""Kenya shillings.

Money is always a whole number of shillings (int). Never a float: 0.1 + 0.2
is not 0.3 in binary floating point, and a till that is off by a cent is
still wrong. Formatting happens only at the edge, for people.
"""

from __future__ import annotations


def format_kes(amount: int) -> str:
    """4500 -> 'KSh 4,500'. Negative amounts (refunds) keep their sign."""
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise TypeError("amount must be an int number of shillings")
    sign = "-" if amount < 0 else ""
    return f"{sign}KSh {abs(amount):,}"


def line_total(unit_price: int, quantity: int) -> int:
    if unit_price < 0 or quantity < 0:
        raise ValueError("price and quantity must not be negative")
    return unit_price * quantity


# Delivery pricing lives here so cart (what the shopper sees) and orders
# (what the shopper pays) can never disagree.
FREE_DELIVERY_FROM_KES = 10_000
DELIVERY_FEE_KES = 350  # flat Nairobi delivery


def delivery_fee(subtotal_kes: int) -> int:
    if subtotal_kes <= 0 or subtotal_kes >= FREE_DELIVERY_FROM_KES:
        return 0
    return DELIVERY_FEE_KES
