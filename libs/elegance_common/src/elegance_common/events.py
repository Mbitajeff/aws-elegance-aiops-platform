"""Domain events: outbox writes, inbox de-duplication and the relay.

Delivery is at-least-once and *not* strictly ordered: a failed event is
retried with backoff while later events go ahead, so one broken consumer
cannot stall every other flow. Consumers must therefore be idempotent (the
inbox) and tolerant of reordering (their state machines).
"""

from __future__ import annotations

import hmac
import json
import logging
import os
import uuid
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

import httpx
from fastapi import Header, HTTPException
from psycopg import Connection
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

log = logging.getLogger(__name__)

INTERNAL_HEADER = "x-elegance-internal-token"


@dataclass(frozen=True)
class Event:
    event_id: str
    type: str
    source: str
    occurred_at: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Mapping[str, Any]) -> Event:
        return cls(
            event_id=str(uuid.UUID(str(d["event_id"]))),
            type=str(d["type"]),
            source=str(d["source"]),
            occurred_at=str(d["occurred_at"]),
            payload=dict(d["payload"]),
        )


def add_event(
    conn: Connection, type_: str, payload: dict[str, Any], *, source: str, now: datetime | None = None
) -> str:
    """Write an event to the outbox inside the caller's transaction."""
    now = now or datetime.now(UTC)
    event_id = str(uuid.uuid4())
    envelope = Event(event_id, type_, source, now.isoformat(), payload).to_dict()
    conn.execute(
        "INSERT INTO outbox (event_id, type, payload, occurred_at) VALUES (%s, %s, %s, %s)",
        (event_id, type_, Jsonb(envelope), now),
    )
    return event_id


def claim(conn: Connection, event_id: str, consumer: str) -> bool:
    """Record that ``consumer`` handled ``event_id``. False means it already had.

    Call inside the same transaction as the handler's writes, so the claim and
    the effects commit or roll back together.
    """
    cur = conn.execute(
        "INSERT INTO inbox (event_id, consumer) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (event_id, consumer),
    )
    return cur.rowcount == 1


class Publisher(Protocol):
    def publish(self, event: Event) -> None: ...


class HttpPublisher:
    """Delivers each event to the internal endpoint of every subscribed service.

    Local and Phase 1 transport. Phase 2 swaps in an EventBridge publisher with
    the same interface; outbox, inbox and handlers do not change.
    """

    def __init__(self, routes: Mapping[str, list[str]], token: str, client: httpx.Client | None = None) -> None:
        self.routes = dict(routes)
        self.token = token
        self.client = client or httpx.Client(timeout=5.0)

    @classmethod
    def from_env(cls) -> HttpPublisher:
        return cls(json.loads(os.environ.get("EVENT_ROUTES", "{}")), os.environ.get("INTERNAL_TOKEN", ""))

    def publish(self, event: Event) -> None:
        for url in self.routes.get(event.type, []):
            r = self.client.post(url, json=event.to_dict(), headers={INTERNAL_HEADER: self.token})
            r.raise_for_status()


def backoff(attempts: int) -> timedelta:
    return timedelta(seconds=min(2**attempts, 60))


def relay_once(
    pool: ConnectionPool,
    publisher: Publisher,
    *,
    batch: int = 50,
    max_attempts: int = 20,
    now: datetime | None = None,
) -> int:
    """Publish one batch of due outbox events. Returns how many were published.

    ``FOR UPDATE SKIP LOCKED`` lets several relay replicas share the work
    without ever publishing the same row concurrently.
    """
    now = now or datetime.now(UTC)
    published = 0
    with pool.connection() as conn, conn.transaction():
        rows = conn.execute(
            "SELECT id, payload, attempts FROM outbox"
            " WHERE published_at IS NULL AND NOT dead AND next_attempt_at <= %s"
            " ORDER BY id LIMIT %s FOR UPDATE SKIP LOCKED",
            (now, batch),
        ).fetchall()
        for row in rows:
            event = Event.from_dict(row["payload"])
            try:
                publisher.publish(event)
            except Exception as exc:
                attempts = row["attempts"] + 1
                dead = attempts >= max_attempts
                conn.execute(
                    "UPDATE outbox SET attempts = %s, next_attempt_at = %s, dead = %s, last_error = %s WHERE id = %s",
                    (attempts, now + backoff(attempts), dead, str(exc)[:500], row["id"]),
                )
                level = logging.ERROR if dead else logging.WARNING
                log.log(
                    level, "event publish failed", extra={"event_type": event.type, "attempts": attempts, "dead": dead}
                )
                continue
            conn.execute("UPDATE outbox SET published_at = %s WHERE id = %s", (now, row["id"]))
            published += 1
    return published


def require_internal_token(x_elegance_internal_token: str = Header(default="")) -> None:
    """FastAPI dependency guarding /internal/* routes. Fails closed if unset."""
    expected = os.environ.get("INTERNAL_TOKEN", "")
    if not expected or not hmac.compare_digest(x_elegance_internal_token, expected):
        raise HTTPException(401, "internal endpoint")
