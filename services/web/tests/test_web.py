from fastapi.testclient import TestClient

from app import main

PRODUCTS = [
    {"name": "Ivory Silk Wrap Dress", "colour": "Ivory", "price_display": "KSh 8,500", "in_stock": True},
    {"name": "Camel <Trench> Coat", "colour": "Camel", "price_display": "KSh 12,800", "in_stock": False},
]


def test_renders_products_with_prices_and_escapes(monkeypatch):
    monkeypatch.setattr(main, "_fetch_products", lambda: PRODUCTS)
    body = TestClient(main.app).get("/").text
    assert "KSh 8,500" in body and "Sold out" in body
    assert "&lt;Trench&gt;" in body and "<Trench>" not in body


def test_catalog_down_still_serves_a_page(monkeypatch):
    monkeypatch.setattr(main, "_fetch_products", lambda: None)
    r = TestClient(main.app).get("/")
    assert r.status_code == 200 and "taking a moment" in r.text


def test_fetch_handles_unreachable_catalog(monkeypatch):
    monkeypatch.setattr(main, "CATALOG_URL", "http://127.0.0.1:9")
    assert main._fetch_products() is None
