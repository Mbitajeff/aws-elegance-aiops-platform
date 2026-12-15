import uuid

from app.mock_payment import Dials

CUSTOMER = {
    "name": "Wanjiru Kamau",
    "email": "Wanjiru@Example.com",
    "phone": "0712345678",
    "address": "Riverside Drive 14",
    "city": "Nairobi",
}


def make_cart(world, lines, checked_out=False):
    cid = str(uuid.uuid4())
    world.carts[cid] = {
        "id": cid,
        "checked_out": checked_out,
        "lines": [{"slug": s, "size": z, "qty": q} for s, z, q in lines],
    }
    return cid


def outbox(pool):
    with pool.connection() as conn:
        return [r["payload"] for r in conn.execute("SELECT payload FROM outbox ORDER BY id")]


def test_happy_checkout_reprices_and_announces(client, world, pool):
    cid = make_cart(world, [("ivory-silk-wrap-dress", "M", 1), ("white-linen-shirt", "M", 1)])
    r = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid})
    assert r.status_code == 201
    o = r.json()
    assert o["status"] == "PAID" and o["ref"].startswith("EL-")
    assert o["subtotal_kes"] == 12400 and o["delivery_kes"] == 0 and o["total_display"] == "KSh 12,400"
    assert o["phone_masked"] == "2547******78" and "email" not in o
    [ev] = outbox(pool)
    assert ev["type"] == "order.placed" and ev["payload"]["cart_id"] == cid
    assert ev["payload"]["first_name"] == "Wanjiru" and "0712345678" not in str(ev)
    assert client.get(f"/api/orders/{o['id']}").json()["ref"] == o["ref"]


def test_small_order_pays_delivery(client, world):
    cid = make_cart(world, [("white-linen-shirt", "M", 1)])
    o = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid}).json()
    assert o["delivery_kes"] == 350 and o["total_kes"] == 4250


def test_idempotency_key(client, world, pool):
    cid = make_cart(world, [("white-linen-shirt", "M", 1)])
    h = {"Idempotency-Key": "chk-1"}
    a = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid}, headers=h)
    b = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid}, headers=h)
    assert a.status_code == 201 and b.status_code == 200 and a.json()["id"] == b.json()["id"]
    assert len(outbox(pool)) == 1


def test_stock_problem_blocks_checkout(client, world):
    cid = make_cart(world, [("ivory-silk-wrap-dress", "M", 6)])
    r = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid})
    assert r.status_code == 409 and r.json()["problems"][0]["reason"] == "only 5 left"


def test_declined_payment_is_recorded(client, world, dials, pool):
    dials["d"] = Dials(latency_ms=0, failure_rate=1.0)
    cid = make_cart(world, [("white-linen-shirt", "M", 1)])
    r = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid})
    assert r.status_code == 402
    with pool.connection() as conn:
        row = conn.execute("SELECT status, failure_reason FROM orders").fetchone()
    assert row["status"] == "PAYMENT_FAILED" and "declined" in row["failure_reason"]
    assert outbox(pool) == []


def test_payment_timeout_is_a_503(client, world, dials):
    dials["d"] = Dials(latency_ms=5000, timeout_ms=3000)
    cid = make_cart(world, [("white-linen-shirt", "M", 1)])
    r = client.post("/api/orders", json={**CUSTOMER, "cart_id": cid})
    assert r.status_code == 503 and "timeout" in r.json()["detail"]


def test_cart_states_and_validation(client, world):
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": str(uuid.uuid4())}).status_code == 404
    empty = make_cart(world, [])
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": empty}).status_code == 422
    done = make_cart(world, [("white-linen-shirt", "M", 1)], checked_out=True)
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": done}).status_code == 409
    cid = make_cart(world, [("white-linen-shirt", "M", 1)])
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": cid, "phone": "123"}).status_code == 422
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": cid, "email": "nope"}).status_code == 422
    world.down = True
    assert client.post("/api/orders", json={**CUSTOMER, "cart_id": cid}).status_code == 503


def test_meta_endpoints(client, monkeypatch):
    monkeypatch.setenv("MOCK_PAYMENT_FAILURE_RATE", "0.25")
    assert client.get("/api/orders/_meta/payment-dials").json()["failure_rate"] == 0.25
    assert client.get("/api/orders/_meta/state-machine").json()["PAID"] == ["CANCELLED", "FULFILLED"]
    assert client.get(f"/api/orders/{uuid.uuid4()}").status_code == 404
