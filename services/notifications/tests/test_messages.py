from fastapi.testclient import TestClient

from app.main import app
from app.messages import order_confirmation


def test_confirmation_text():
    msg = order_confirmation(first_name="Wanjiru", order_ref="EL-7K2Q", items=2, total_kes=13350)
    assert "Order EL-7K2Q: 2 items, KSh 13,350." in msg


def test_singular():
    assert "1 item," in order_confirmation(first_name="Otieno", order_ref="EL-1", items=1, total_kes=3200)


def test_health():
    assert TestClient(app).get("/healthz").json() == {"status": "ok"}
