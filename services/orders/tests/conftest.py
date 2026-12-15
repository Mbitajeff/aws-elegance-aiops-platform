import json
import random
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import build_app
from app.mock_payment import Dials, MockPaymentProvider
from elegance_common.db import make_pool, migrate
from elegance_common.pii import PiiCipher, new_key
from elegance_common.service import InternalClient
from elegance_common.testing import require_postgres, temporary_database

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


class World:
    """Fake cart and catalog services the tests can reshape."""

    def __init__(self):
        self.carts = {}
        self.stock = {("ivory-silk-wrap-dress", "M"): (8500, 5), ("white-linen-shirt", "M"): (3900, 10)}
        self.down = False

    def cart_handler(self, req: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("cart down")
        cid = req.url.path.rsplit("/", 1)[-1]
        if cid not in self.carts:
            return httpx.Response(404, json={"detail": "cart not found"})
        return httpx.Response(200, json=self.carts[cid])

    def catalog_handler(self, req: httpx.Request) -> httpx.Response:
        out = []
        for it in json.loads(req.content)["items"]:
            price, units = self.stock.get((it["slug"], it["size"]), (None, 0))
            ok = price is not None and units >= it["qty"]
            out.append(
                {
                    **it,
                    "ok": ok,
                    "name": it["slug"].replace("-", " ").title(),
                    "unit_price_kes": price,
                    "available_units": units,
                    "reason": None if ok else f"only {units} left",
                }
            )
        return httpx.Response(200, json=out)


@pytest.fixture(scope="session")
def pool():
    require_postgres()
    with temporary_database("elegance_orders") as url:
        migrate(url, MIGRATIONS)
        p = make_pool(url, name="orders-test")
        yield p
        p.close()


@pytest.fixture
def world():
    return World()


@pytest.fixture
def dials():
    return {"d": Dials(latency_ms=0, failure_rate=0.0)}


@pytest.fixture
def client(pool, world, dials):
    with pool.connection() as conn:
        conn.execute("TRUNCATE order_history, orders, outbox")

    class Provider(MockPaymentProvider):
        def charge(self, amount_kes):
            self.dials = dials["d"]
            return super().charge(amount_kes)

    mk = lambda h: InternalClient("http://svc", token="t", client=httpx.Client(transport=httpx.MockTransport(h)))  # noqa: E731
    app = build_app(
        pool,
        cart=mk(world.cart_handler),
        catalog=mk(world.catalog_handler),
        cipher=PiiCipher(new_key(), new_key()),
        provider=Provider(dials["d"], rng=random.Random(7), sleep=lambda s: None),  # noqa: S311
    )
    with TestClient(app) as c:
        yield c
