import itertools
import random

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.mock_payment import Dials, MockPaymentProvider, PaymentDeclined, PaymentTimeout
from app.states import ALLOWED, IllegalTransition, OrderStatus, move


@pytest.mark.parametrize("src,dst", list(itertools.product(OrderStatus, OrderStatus)))
def test_every_pair_is_allowed_or_rejected(src, dst):
    if dst in ALLOWED[src]:
        assert move(src, dst) is dst
    else:
        with pytest.raises(IllegalTransition):
            move(src, dst)


def test_cannot_ship_unpaid_order():
    with pytest.raises(IllegalTransition):
        move(OrderStatus.PENDING_PAYMENT, OrderStatus.FULFILLED)


def provider(**kw):
    slept = []
    rng = random.Random(42)  # noqa: S311 - deterministic simulation
    p = MockPaymentProvider(Dials(**kw), rng=rng, sleep=slept.append)
    return p, slept


def test_healthy_dials_always_pay():
    p, slept = provider(latency_ms=150, failure_rate=0.0)
    refs = {p.charge(8500) for _ in range(50)}
    assert len(refs) == 50 and all(r.startswith("MOCK-") for r in refs)
    assert slept == [0.15] * 50


def test_failure_rate_dial():
    p, _ = provider(latency_ms=0, failure_rate=0.3)
    outcomes = []
    for _ in range(2000):
        try:
            p.charge(100)
            outcomes.append(True)
        except PaymentDeclined:
            outcomes.append(False)
    assert 0.27 < outcomes.count(False) / len(outcomes) < 0.33


def test_latency_beyond_timeout_times_out():
    p, slept = provider(latency_ms=5000, timeout_ms=3000)
    with pytest.raises(PaymentTimeout):
        p.charge(100)
    assert slept == [3.0]


@pytest.mark.parametrize("kw", [{"failure_rate": 1.5}, {"latency_ms": -1}, {"timeout_ms": 0}])
def test_bad_dials_rejected(kw):
    with pytest.raises(ValueError):
        Dials(**kw)


def test_api(monkeypatch):
    monkeypatch.setenv("MOCK_PAYMENT_FAILURE_RATE", "0.25")
    c = TestClient(app)
    assert c.get("/api/orders/_meta/payment-dials").json()["failure_rate"] == 0.25
    assert c.get("/api/orders/_meta/state-machine").json()["PAID"] == ["CANCELLED", "FULFILLED"]
    assert c.post("/api/orders").status_code == 501
