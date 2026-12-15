import pytest
from fastapi.testclient import TestClient

from app.cart import Cart, CartError
from app.main import app


def test_totals_and_free_delivery_threshold():
    c = Cart()
    c.add("white-linen-shirt", "M", 2, 3900)
    assert c.subtotal_kes == 7800 and c.delivery_kes == 350 and c.total_kes == 8150
    c.add("beaded-evening-clutch", "One size", 1, 3200)
    assert c.subtotal_kes == 11000 and c.delivery_kes == 0


def test_same_item_and_size_merges():
    c = Cart()
    c.add("ankara-pleated-midi-skirt", "S", 1, 4500)
    c.add("ankara-pleated-midi-skirt", "S", 2, 4500)
    c.add("ankara-pleated-midi-skirt", "M", 1, 4500)
    assert [(ln.size, ln.quantity) for ln in c.lines] == [("S", 3), ("M", 1)]


def test_limits():
    c = Cart()
    with pytest.raises(CartError):
        c.add("x", "S", 0, 100)
    c.add("x", "S", 10, 100)
    with pytest.raises(CartError):
        c.add("x", "S", 1, 100)
    for i in range(19):
        c.add(f"p{i}", "S", 1, 100)
    with pytest.raises(CartError):
        c.add("one-too-many", "S", 1, 100)


def test_empty_cart_has_no_delivery_fee():
    c = Cart()
    c.add("x", "S", 1, 100)
    c.remove("x", "S")
    assert c.total_kes == 0


def test_api_limits_and_stub():
    client = TestClient(app)
    assert client.get("/api/cart/_meta/limits").json()["free_delivery_from_kes"] == 10000
    assert client.post("/api/cart/items").status_code == 501
