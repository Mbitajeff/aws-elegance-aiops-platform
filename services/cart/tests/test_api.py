import uuid
from datetime import UTC, datetime

from elegance_common.events import INTERNAL_HEADER

SHIRT = {"slug": "white-linen-shirt", "size": "M", "qty": 2}


def new_cart(client):
    r = client.post("/api/cart")
    assert r.status_code == 201
    return r.json()["id"]


def test_add_merge_totals_and_delivery(client):
    cid = new_cart(client)
    c = client.post(f"/api/cart/{cid}/items", json=SHIRT).json()
    assert c["item_count"] == 2 and c["subtotal_kes"] == 7800 and c["delivery_display"] == "KSh 350"
    assert c["to_free_delivery_kes"] == 2200
    c = client.post(f"/api/cart/{cid}/items", json={**SHIRT, "qty": 1}).json()
    assert c["lines"][0]["qty"] == 3 and c["lines"][0]["line_total_display"] == "KSh 11,700"
    assert c["delivery_kes"] == 0 and c["total_display"] == "KSh 11,700"


def test_set_and_remove(client):
    cid = new_cart(client)
    client.post(f"/api/cart/{cid}/items", json=SHIRT)
    assert client.put(f"/api/cart/{cid}/items", json={**SHIRT, "qty": 5}).json()["item_count"] == 5
    assert client.put(f"/api/cart/{cid}/items", json={**SHIRT, "qty": 0}).json()["lines"] == []


def test_stock_and_unknown_products_rejected(client):
    cid = new_cart(client)
    r = client.post(f"/api/cart/{cid}/items", json={"slug": "camel-trench-coat", "size": "M", "qty": 1})
    assert r.status_code == 409 and r.json()["detail"] == "only 0 left"
    r = client.post(f"/api/cart/{cid}/items", json={"slug": "charcoal-wool-two-piece-suit", "size": "48", "qty": 4})
    assert r.status_code == 409
    assert client.post(f"/api/cart/{cid}/items", json={"slug": "ghost", "size": "M", "qty": 1}).status_code == 409


def test_errors(client, catalog_down):
    assert client.get(f"/api/cart/{uuid.uuid4()}").status_code == 404
    assert client.get("/api/cart/not-a-uuid").status_code == 422
    cid = new_cart(client)
    catalog_down["down"] = True
    assert client.post(f"/api/cart/{cid}/items", json=SHIRT).status_code == 503


def test_order_placed_freezes_cart(client):
    cid = new_cart(client)
    client.post(f"/api/cart/{cid}/items", json=SHIRT)
    ev = {
        "event_id": str(uuid.uuid4()),
        "type": "order.placed",
        "source": "orders",
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": {"cart_id": cid, "items": []},
    }
    assert client.post("/internal/events", json=ev).status_code == 401
    assert client.post("/internal/events", json=ev, headers={INTERNAL_HEADER: "t0k"}).json() == {
        "result": "checked-out"
    }
    assert client.get(f"/api/cart/{cid}").json()["checked_out"] is True
    assert client.post(f"/api/cart/{cid}/items", json=SHIRT).status_code == 410


def test_limits_endpoint(client):
    assert client.get("/api/cart/_meta/limits").json()["free_delivery_from_kes"] == 10000
