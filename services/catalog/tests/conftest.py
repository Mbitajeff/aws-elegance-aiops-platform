from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import build_app
from elegance_common.db import make_pool, migrate
from elegance_common.testing import require_postgres, temporary_database

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


@pytest.fixture(scope="session")
def pool():
    require_postgres()
    with temporary_database("elegance_catalog") as url:
        migrate(url, MIGRATIONS)
        p = make_pool(url, name="catalog-test")
        yield p
        p.close()


@pytest.fixture
def client(pool, monkeypatch):
    monkeypatch.setenv("INTERNAL_TOKEN", "t0k")
    # Each test starts from the seeded catalogue.
    with pool.connection() as conn:
        conn.execute("TRUNCATE inbox, outbox")
    with TestClient(build_app(pool)) as c:
        yield c
