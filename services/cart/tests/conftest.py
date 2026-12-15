from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import build_app
from elegance_common.db import make_pool, migrate
from elegance_common.service import InternalClient
from elegance_common.testing import require_postgres, temporary_database

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"

# A tiny fake catalog: price and stock per (slug, size).
STOCK = {
    ("white-linen-shirt", "M"): (3900, 10),
    ("beaded-evening-clutch", "One size"): (3200, 12),
    ("charcoal-wool-two-piece-suit", "48"): (24000, 3),
    ("camel-trench-coat", "M"): (12800, 0),
}


def fake_catalog(request: httpx.Request) -> httpx.Response:
    import json

    out = []
    for it in json.loads(request.content)["items"]:
        price, units = STOCK.get((it["slug"], it["size"]), (None, None))
        if price is None:
            out.append({**it, "ok": False, "reason": "unknown product or size"})
        else:
            ok = units >= it["qty"]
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
    with temporary_database("elegance_cart") as url:
        migrate(url, MIGRATIONS)
        p = make_pool(url, name="cart-test")
        yield p
        p.close()


@pytest.fixture
def catalog_down():
    return {"down": False}


@pytest.fixture
def client(pool, monkeypatch, catalog_down):
    monkeypatch.setenv("INTERNAL_TOKEN", "t0k")

    def handler(req):
        if catalog_down["down"]:
            raise httpx.ConnectError("catalog down")
        return fake_catalog(req)

    cat = InternalClient("http://catalog", token="t0k", client=httpx.Client(transport=httpx.MockTransport(handler)))
    with TestClient(build_app(pool, cat)) as c:
        yield c
