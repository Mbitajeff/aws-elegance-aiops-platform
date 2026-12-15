import json
import logging

from fastapi.testclient import TestClient

from elegance_common.app import create_app
from elegance_common.logging import JsonFormatter


def test_health_ready_version():
    client = TestClient(create_app("demo", version="1.2.3"))
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").json() == {"status": "ready"}
    assert client.get("/version").json() == {"service": "demo", "version": "1.2.3"}


def test_readiness_fails_when_a_check_fails():
    async def db_down() -> bool:
        return False

    client = TestClient(create_app("demo", readiness_checks=[db_down]))
    r = client.get("/readyz")
    assert r.status_code == 503
    assert client.get("/healthz").status_code == 200  # liveness unaffected


def test_request_id_is_propagated():
    client = TestClient(create_app("demo"))
    assert client.get("/healthz", headers={"x-request-id": "abc"}).headers["x-request-id"] == "abc"
    assert client.get("/healthz").headers["x-request-id"]


def test_json_formatter_redacts_message_and_extras():
    record = logging.makeLogRecord(
        {"msg": "sending STK to %s", "args": ("0712345678",), "levelname": "INFO", "phone": "+254712345678"}
    )
    out = json.loads(JsonFormatter("orders").format(record))
    assert out["msg"] == "sending STK to 2547******78"
    assert out["phone"] == "2547******78"
    assert out["service"] == "orders"
