"""Order state machine, kept as data so every transition can be tested."""

from __future__ import annotations

from enum import StrEnum


class OrderStatus(StrEnum):
    PENDING_PAYMENT = "PENDING_PAYMENT"
    PAID = "PAID"
    PAYMENT_FAILED = "PAYMENT_FAILED"
    FULFILLED = "FULFILLED"
    CANCELLED = "CANCELLED"


S = OrderStatus
ALLOWED: dict[OrderStatus, frozenset[OrderStatus]] = {
    S.PENDING_PAYMENT: frozenset({S.PAID, S.PAYMENT_FAILED, S.CANCELLED}),
    S.PAID: frozenset({S.FULFILLED, S.CANCELLED}),
    S.PAYMENT_FAILED: frozenset(),
    S.FULFILLED: frozenset(),
    S.CANCELLED: frozenset(),
}


class IllegalTransition(Exception):
    pass


def move(src: OrderStatus, dst: OrderStatus) -> OrderStatus:
    if dst not in ALLOWED[src]:
        raise IllegalTransition(f"{src} -> {dst}")
    return dst
