from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from elegance_common.db import make_pool, migrate
from elegance_common.events import (
    INTERNAL_HEADER,
    Event,
    add_event,
    claim,
    relay_once,
    require_internal_token,
)

T0 = datetime(2026, 12, 20, 6, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def pool(pg_url, tmp_path_factory):
    empty = tmp_path_factory.mktemp("no_service_migrations")
    assert migrate(pg_url, Path(empty)) == ["common/0000_events"]
    assert migrate(pg_url, Path(empty)) == []  # idempotent
    p = make_pool(pg_url, name="test")
    yield p
    p.close()


@pytest.fixture(autouse=True)
def clean(pool):
    with pool.connection() as conn:
        conn.execute("TRUNCATE outbox, inbox")


class Recorder:
    def __init__(self, fail_types=()):
        self.seen: list[Event] = []
        self.fail_types = set(fail_types)

    def publish(self, event):
        if event.type in self.fail_types:
            raise RuntimeError("consumer down")
        self.seen.append(event)


def _add(pool, type_, n=1):
    with pool.connection() as conn:
        return [add_event(conn, type_, {"i": i}, source="test", now=T0) for i in range(n)]


def test_event_only_exists_if_transaction_commits(pool):
    with pool.connection() as conn:
        add_event(conn, "x.happened", {}, source="test", now=T0)
        conn.rollback()
    rec = Recorder()
    assert relay_once(pool, rec, now=T0) == 0


def test_relay_publishes_in_order_once(pool):
    ids = _add(pool, "order.placed", 3)
    rec = Recorder()
    assert relay_once(pool, rec, now=T0) == 3
    assert [e.event_id for e in rec.seen] == ids
    assert relay_once(pool, rec, now=T0) == 0


def test_failed_event_backs_off_without_blocking_others(pool):
    _add(pool, "order.cancelled")
    _add(pool, "order.placed")
    rec = Recorder(fail_types={"order.cancelled"})
    assert relay_once(pool, rec, now=T0) == 1
    assert [e.type for e in rec.seen] == ["order.placed"]
    assert relay_once(pool, rec, now=T0 + timedelta(milliseconds=500)) == 0  # backing off
    rec.fail_types.clear()
    assert relay_once(pool, rec, now=T0 + timedelta(seconds=3)) == 1


def test_event_goes_dead_after_max_attempts(pool):
    _add(pool, "order.cancelled")
    rec = Recorder(fail_types={"order.cancelled"})
    t = T0
    for _ in range(3):
        relay_once(pool, rec, now=t, max_attempts=3)
        t += timedelta(minutes=5)
    with pool.connection() as conn:
        row = conn.execute("SELECT dead, attempts, last_error FROM outbox").fetchone()
    assert row["dead"] and row["attempts"] == 3 and "consumer down" in row["last_error"]


def test_inbox_claims_once(pool):
    with pool.connection() as conn:
        assert claim(conn, "6f1c1f7e-0000-4000-8000-000000000001", "orders")
        assert not claim(conn, "6f1c1f7e-0000-4000-8000-000000000001", "orders")
        assert claim(conn, "6f1c1f7e-0000-4000-8000-000000000001", "notifications")


def test_internal_token_fails_closed(monkeypatch):
    app = FastAPI()

    @app.post("/internal/x", dependencies=[Depends(require_internal_token)])
    def x():
        return {"ok": True}

    c = TestClient(app)
    monkeypatch.delenv("INTERNAL_TOKEN", raising=False)
    assert c.post("/internal/x", headers={INTERNAL_HEADER: ""}).status_code == 401
    monkeypatch.setenv("INTERNAL_TOKEN", "s3cret")
    assert c.post("/internal/x").status_code == 401
    assert c.post("/internal/x", headers={INTERNAL_HEADER: "wrong"}).status_code == 401
    assert c.post("/internal/x", headers={INTERNAL_HEADER: "s3cret"}).status_code == 200
