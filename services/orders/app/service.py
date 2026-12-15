"""Checkout: read the cart, re-price from catalog, charge, record, announce.

The order row is written before the charge, so a failed or timed-out payment
still leaves a record an engineer (or Vazi) can find.
"""

from __future__ import annotations

import logging
import secrets
import uuid
from typing import Any

from psycopg.errors import UniqueViolation
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

from app.mock_payment import Dials, MockPaymentProvider, PaymentDeclined, PaymentTimeout
from app.states import OrderStatus, move
from elegance_common.events import add_event
from elegance_common.money import delivery_fee, format_kes
from elegance_common.msisdn import mask_msisdn, normalize_msisdn
from elegance_common.pii import PiiCipher
from elegance_common.service import InternalClient

log = logging.getLogger("orders")
S = OrderStatus
REF_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class CheckoutError(Exception):
    status = 400


class NotFound(CheckoutError):
    status = 404


class Conflict(CheckoutError):
    status = 409

    def __init__(self, msg: str, problems: list[dict] | None = None) -> None:
        super().__init__(msg)
        self.problems = problems or []


class Invalid(CheckoutError):
    status = 422


class PaymentFailed(CheckoutError):
    status = 402


class PaymentUnavailable(CheckoutError):
    status = 503


def new_ref() -> str:
    return "EL-" + "".join(secrets.choice(REF_ALPHABET) for _ in range(6))


def view(row: dict[str, Any], cipher: PiiCipher | None = None) -> dict[str, Any]:
    phone = cipher.decrypt(row["phone_enc"], purpose="phone") if cipher else None
    return {
        "id": str(row["id"]),
        "ref": row["ref"],
        "status": row["status"],
        "items": row["items"],
        "subtotal_kes": row["subtotal_kes"],
        "delivery_kes": row["delivery_kes"],
        "total_kes": row["total_kes"],
        "total_display": format_kes(row["total_kes"]),
        "customer_name": row["customer_name"],
        "phone_masked": mask_msisdn(phone) if phone else None,
        "city": row["city"],
        "failure_reason": row["failure_reason"],
        "created_at": row["created_at"].isoformat(),
    }


def _history(conn, order_id: str, src: str | None, dst: str, cause: str) -> None:
    conn.execute(
        "INSERT INTO order_history (order_id, from_status, to_status, cause) VALUES (%s, %s, %s, %s)",
        (order_id, src, dst, cause),
    )


def place_order(
    *,
    pool: ConnectionPool,
    cart: InternalClient,
    catalog: InternalClient,
    cipher: PiiCipher,
    provider: MockPaymentProvider | None,
    cart_id: str,
    name: str,
    email: str,
    phone: str,
    address: str,
    city: str,
    idempotency_key: str | None,
) -> tuple[dict[str, Any], bool]:
    try:
        msisdn = normalize_msisdn(phone)
    except ValueError:
        raise Invalid("phone must be a Kenyan mobile number") from None

    if idempotency_key:
        with pool.connection() as conn:
            row = conn.execute("SELECT * FROM orders WHERE idempotency_key = %s", (idempotency_key,)).fetchone()
        if row:
            return view(row, cipher), False

    r = cart.request("GET", f"/api/cart/{cart_id}")
    if r.status_code == 404:
        raise NotFound("cart not found")
    r.raise_for_status()
    c = r.json()
    if c["checked_out"]:
        raise Conflict("this cart has already been checked out")
    if not c["lines"]:
        raise Invalid("your bag is empty")

    wanted = [{"slug": ln["slug"], "size": ln["size"], "qty": ln["qty"]} for ln in c["lines"]]
    q = catalog.request("POST", "/internal/quote", json={"items": wanted})
    q.raise_for_status()
    quotes = q.json()
    problems = [{"slug": x["slug"], "size": x["size"], "reason": x["reason"]} for x in quotes if not x["ok"]]
    if problems:
        raise Conflict("some items are no longer available", problems)

    items = [
        {
            "slug": x["slug"],
            "size": x["size"],
            "qty": x["qty"],
            "name": x["name"],
            "unit_price_kes": x["unit_price_kes"],
        }
        for x in quotes
    ]
    subtotal = sum(i["qty"] * i["unit_price_kes"] for i in items)
    delivery = delivery_fee(subtotal)
    order_id = str(uuid.uuid4())

    try:
        with pool.connection() as conn, conn.transaction():
            row = conn.execute(
                "INSERT INTO orders (id, ref, cart_id, status, items, subtotal_kes, delivery_kes, total_kes,"
                " customer_name, email_enc, phone_enc, address, city, idempotency_key)"
                " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *",
                (
                    order_id,
                    new_ref(),
                    cart_id,
                    S.PENDING_PAYMENT,
                    Jsonb(items),
                    subtotal,
                    delivery,
                    subtotal + delivery,
                    name.strip(),
                    cipher.encrypt(email.strip().lower(), purpose="email"),
                    cipher.encrypt(msisdn, purpose="phone"),
                    address.strip(),
                    city.strip(),
                    idempotency_key,
                ),
            ).fetchone()
            _history(conn, order_id, None, S.PENDING_PAYMENT, "checkout")
    except UniqueViolation:
        with pool.connection() as conn:
            row = conn.execute("SELECT * FROM orders WHERE idempotency_key = %s", (idempotency_key,)).fetchone()
        if row:
            return view(row, cipher), False
        raise

    provider = provider or MockPaymentProvider(Dials.from_env())
    try:
        payment_ref = provider.charge(row["total_kes"])
    except (PaymentDeclined, PaymentTimeout) as exc:
        reason = str(exc)
        with pool.connection() as conn, conn.transaction():
            conn.execute(
                "UPDATE orders SET status = %s, failure_reason = %s, updated_at = now() WHERE id = %s",
                (move(S.PENDING_PAYMENT, S.PAYMENT_FAILED), reason, order_id),
            )
            _history(conn, order_id, S.PENDING_PAYMENT, S.PAYMENT_FAILED, reason)
        log.error("payment failed", extra={"order_ref": row["ref"], "reason": reason})
        if isinstance(exc, PaymentTimeout):
            raise PaymentUnavailable("payment provider timeout, please try again") from None
        raise PaymentFailed("your payment was declined") from None

    with pool.connection() as conn, conn.transaction():
        row = conn.execute(
            "UPDATE orders SET status = %s, payment_ref = %s, updated_at = now() WHERE id = %s RETURNING *",
            (move(S.PENDING_PAYMENT, S.PAID), payment_ref, order_id),
        ).fetchone()
        _history(conn, order_id, S.PENDING_PAYMENT, S.PAID, "payment captured")
        add_event(
            conn,
            "order.placed",
            {
                "order_id": order_id,
                "ref": row["ref"],
                "cart_id": cart_id,
                "items": [{"slug": i["slug"], "size": i["size"], "qty": i["qty"]} for i in items],
                "item_count": sum(i["qty"] for i in items),
                "total_kes": row["total_kes"],
                "first_name": name.strip().split()[0],
                "phone_masked": mask_msisdn(msisdn),
            },
            source="orders",
        )
    log.info("order placed", extra={"order_ref": row["ref"], "total_kes": row["total_kes"]})
    return view(row, cipher), True


def get_order(pool: ConnectionPool, cipher: PiiCipher, order_id: str) -> dict[str, Any]:
    with pool.connection() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = %s", (order_id,)).fetchone()
    if row is None:
        raise NotFound("order not found")
    return view(row, cipher)
