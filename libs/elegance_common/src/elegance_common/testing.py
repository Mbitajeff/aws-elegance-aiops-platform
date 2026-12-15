"""Test helpers: a throwaway Postgres database per test session.

Set TEST_DATABASE_URL (default postgresql://postgres@localhost:5432/postgres).
Tests that need Postgres are skipped when it is unreachable, so unit tests
still run anywhere.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg import sql

ADMIN_URL = os.environ.get("TEST_DATABASE_URL", "postgresql://postgres@localhost:5432/postgres")


def postgres_available() -> bool:
    try:
        with psycopg.connect(ADMIN_URL, connect_timeout=2):
            return True
    except Exception:
        return False


def require_postgres() -> None:
    """Skip Postgres tests when there is no server, unless REQUIRE_POSTGRES=1 (CI),
    where a missing database must fail the build instead of silently skipping."""
    import pytest

    if postgres_available():
        return
    if os.environ.get("REQUIRE_POSTGRES") == "1":
        pytest.fail(f"Postgres required but unreachable at {ADMIN_URL}")
    pytest.skip("Postgres not available (set TEST_DATABASE_URL)")


def _with_db(url: str, dbname: str) -> str:
    info = psycopg.conninfo.conninfo_to_dict(url)
    info["dbname"] = dbname
    return psycopg.conninfo.make_conninfo(**info)


@contextmanager
def temporary_database(prefix: str = "elegance_test") -> Iterator[str]:
    name = f"{prefix}_{uuid.uuid4().hex[:10]}"
    with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        yield _with_db(ADMIN_URL, name)
    finally:
        with psycopg.connect(ADMIN_URL, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))
