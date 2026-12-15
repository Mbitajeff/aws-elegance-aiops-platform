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


def test_order_placed_sends_confirmation(monkeypatch, capsys):
    import uuid
    from datetime import UTC, datetime

    from elegance_common.events import INTERNAL_HEADER

    monkeypatch.setenv("INTERNAL_TOKEN", "t0k")
    c = TestClient(app)
    ev = {
        "event_id": str(uuid.uuid4()),
        "type": "order.placed",
        "source": "orders",
        "occurred_at": datetime.now(UTC).isoformat(),
        "payload": {
            "ref": "EL-7K2Q",
            "first_name": "Wanjiru",
            "item_count": 2,
            "total_kes": 12400,
            "phone_masked": "2547******78",
        },
    }
    assert c.post("/internal/events", json=ev).status_code == 401
    assert c.post("/internal/events", json=ev, headers={INTERNAL_HEADER: "t0k"}).json() == {"result": "sent"}
    out = capsys.readouterr().out
    assert "EL-7K2Q" in out and "KSh 12,400" in out
