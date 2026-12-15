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
    with temporary_database("elegance_users") as url:
        migrate(url, MIGRATIONS)
        p = make_pool(url, name="users-test")
        yield p
        p.close()


@pytest.fixture
def client(pool, monkeypatch):
    monkeypatch.setenv("TOKEN_SIGNING_KEY", "k" * 40)
    with pool.connection() as conn:
        conn.execute("TRUNCATE app_user")
    with TestClient(build_app(pool)) as c:
        yield c
