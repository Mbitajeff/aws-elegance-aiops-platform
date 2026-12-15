"""Postgres access: a connection pool and a forward-only migration runner."""

from __future__ import annotations

import hashlib
import logging
from importlib import resources
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

log = logging.getLogger(__name__)


def make_pool(url: str, *, name: str, min_size: int = 1, max_size: int = 10) -> ConnectionPool:
    """Pool whose connections return rows as dicts. Callers manage transactions."""
    return ConnectionPool(
        url,
        name=name,
        min_size=min_size,
        max_size=max_size,
        # Always talk UTC to the database; convert to Africa/Nairobi only for display.
        kwargs={"row_factory": dict_row, "options": "-c TimeZone=UTC"},
        open=True,
    )


def ping(pool: ConnectionPool) -> bool:
    try:
        with pool.connection(timeout=2) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:  # readiness must never raise
        return False


def _common_sql_dir() -> Path:
    return Path(str(resources.files("elegance_common") / "sql"))


def migrate(url: str, service_dir: Path, *, include_common: bool = True) -> list[str]:
    """Apply pending ``*.sql`` files in order, once each, under an advisory lock.

    Several replicas can start at once; the lock makes exactly one of them
    apply migrations while the others wait and then find nothing to do.
    Returns the versions applied by this call.
    """
    sources: list[tuple[str, Path]] = []
    if include_common:
        sources += [(f"common/{p.stem}", p) for p in sorted(_common_sql_dir().glob("*.sql"))]
    sources += [(p.stem, p) for p in sorted(Path(service_dir).glob("*.sql"))]

    lock_key = int.from_bytes(hashlib.sha256(b"elegance-migrations").digest()[:4], "big")
    applied_now: list[str] = []
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("SELECT pg_advisory_lock(%s)", (lock_key,))
        try:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations ("
                " version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
            )
            done = {r[0] for r in conn.execute("SELECT version FROM schema_migrations")}
            for version, path in sources:
                if version in done:
                    continue
                with conn.transaction():
                    conn.execute(path.read_text())
                    conn.execute("INSERT INTO schema_migrations (version) VALUES (%s)", (version,))
                applied_now.append(version)
                log.info("migration applied", extra={"version": version})
        finally:
            conn.execute("SELECT pg_advisory_unlock(%s)", (lock_key,))
    return applied_now
