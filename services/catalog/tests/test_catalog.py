from fastapi.testclient import TestClient

from app.main import app
from app.seed import PRODUCTS

client = TestClient(app)


def test_every_price_is_whole_shillings():
    assert all(isinstance(p.price_kes, int) and p.price_kes > 0 for p in PRODUCTS)


def test_slugs_unique():
    assert len({p.slug for p in PRODUCTS}) == len(PRODUCTS)


def test_list_and_display_price():
    items = client.get("/api/catalog/products").json()
    assert len(items) == len(PRODUCTS)
    gown = next(i for i in items if i["slug"] == "emerald-satin-evening-gown")
    assert gown["price_kes"] == 14500 and gown["price_display"] == "KSh 14,500"


def test_filter_search_sort():
    r = client.get("/api/catalog/products", params={"collection": "african-prints", "sort": "price_asc"}).json()
    assert [i["price_kes"] for i in r] == [4500, 6200]
    assert [i["slug"] for i in client.get("/api/catalog/products", params={"q": "LINEN"}).json()] == [
        "white-linen-shirt"
    ]
    assert client.get("/api/catalog/products", params={"collection": "nope"}).status_code == 404


def test_sold_out_items_can_be_hidden():
    slugs = [i["slug"] for i in client.get("/api/catalog/products", params={"in_stock_only": True}).json()]
    assert "camel-trench-coat" not in slugs


def test_detail_and_collections():
    d = client.get("/api/catalog/products/leather-ankle-boots").json()
    assert d["stock"]["40"] == 3 and d["sizes"][0] == "38"
    assert client.get("/api/catalog/products/missing").status_code == 404
    counts = {c["slug"]: c["products"] for c in client.get("/api/catalog/collections").json()}
    assert counts["evening"] == 2 and sum(counts.values()) == len(PRODUCTS)
