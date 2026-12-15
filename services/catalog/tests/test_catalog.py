import uuid
from datetime import UTC, datetime

from elegance_common.events import INTERNAL_HEADER

H = {INTERNAL_HEADER: "t0k"}


def test_collections_and_counts(client):
    cols = client.get("/api/catalog/collections").json()
    assert [c["slug"] for c in cols][:2] == ["evening", "tailoring"]
    assert sum(c["products"] for c in cols) == 17


def test_products_shape_and_prices(client):
    items = client.get("/api/catalog/products").json()
    assert len(items) == 17
    gown = next(i for i in items if i["slug"] == "emerald-satin-evening-gown")
    assert gown["price_display"] == "KSh 14,500" and gown["compare_at_display"] == "KSh 18,000"
    assert gown["badge"] == "NEW" and gown["sizes"] == ["S", "M", "L", "XL"]
    assert all(isinstance(i["price_kes"], int) for i in items)


def test_filters_and_sorting(client):
    r = client.get("/api/catalog/products", params={"collection": "african-prints", "sort": "price_asc"}).json()
    assert [i["price_kes"] for i in r] == sorted(i["price_kes"] for i in r) and len(r) == 4
    assert [i["slug"] for i in client.get("/api/catalog/products", params={"q": "linen"}).json()][:1]
    cheap = client.get("/api/catalog/products", params={"max_price": 4000}).json()
    assert all(i["price_kes"] <= 4000 for i in cheap)
    in_xl = client.get("/api/catalog/products", params={"size": "XL"}).json()
    assert "emerald-satin-evening-gown" not in [i["slug"] for i in in_xl]  # XL sold out
    stocked = [i["slug"] for i in client.get("/api/catalog/products", params={"in_stock_only": True}).json()]
    assert "camel-trench-coat" not in stocked
    assert client.get("/api/catalog/products", params={"sort": "bogus"}).status_code == 422


def test_detail_facets_and_404(client):
    d = client.get("/api/catalog/products/leather-ankle-boots").json()
    assert d["stock"]["40"] == 3 and d["details"][0] == "Full-grain leather"
    assert client.get("/api/catalog/products/nope").status_code == 404
    f = client.get("/api/catalog/facets").json()
    assert f["sizes"] == ["S", "M", "L", "XL", "38", "39", "40", "41", "42", "46", "48", "50", "52", "One size"]
    assert f["price_min_kes"] == 1800 and f["price_max_kes"] == 24000


def test_quote_requires_token_and_checks_stock(client):
    body = {
        "items": [
            {"slug": "white-linen-shirt", "size": "M", "qty": 2},
            {"slug": "camel-trench-coat", "size": "M", "qty": 1},
            {"slug": "ghost", "size": "M", "qty": 1},
        ]
    }
    assert client.post("/internal/quote", json=body).status_code == 401
    q = client.post("/internal/quote", json=body, headers=H).json()
    assert q[0]["ok"] and q[0]["unit_price_kes"] == 3900
    assert not q[1]["ok"] and q[1]["reason"] == "only 0 left"
    assert not q[2]["ok"]


def test_order_placed_reduces_stock_once(client):
    before = client.get("/api/catalog/products/beaded-evening-clutch").json()["stock"]["One size"]
    ev = {
        "event_id": str(uuid.uuid4()),
        "type": "order.placed",
        "source": "orders",
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": {"ref": "EL-TEST", "items": [{"slug": "beaded-evening-clutch", "size": "One size", "qty": 2}]},
    }
    assert client.post("/internal/events", json=ev, headers=H).json() == {"result": "stock-updated"}
    assert client.post("/internal/events", json=ev, headers=H).json() == {"result": "duplicate"}
    after = client.get("/api/catalog/products/beaded-evening-clutch").json()["stock"]["One size"]
    assert after == before - 2
