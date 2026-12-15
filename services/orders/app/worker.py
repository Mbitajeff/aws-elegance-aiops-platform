"""orders-worker: publishes order.placed from the outbox to catalog, cart and notifications.

Run with ``python -m app.worker``. Safe with more than one replica (SKIP LOCKED).
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

from elegance_common.db import make_pool
from elegance_common.events import HttpPublisher, relay_once
from elegance_common.logging import configure_logging
from elegance_common.worker import Step, run_forever


def purge(pool, days: int = 7) -> int:
    with pool.connection() as conn:
        cur = conn.execute(
            "DELETE FROM outbox WHERE published_at IS NOT NULL AND published_at < %s",
            (datetime.now(UTC) - timedelta(days=days),),
        )
    return cur.rowcount


def main() -> None:
    configure_logging("orders-worker", os.environ.get("LOG_LEVEL", "INFO"))
    pool = make_pool(os.environ["DATABASE_URL"], name="orders-worker", max_size=3)
    publisher = HttpPublisher.from_env()
    run_forever(
        [
            Step("relay", lambda: relay_once(pool, publisher), every_s=0.5),
            Step("purge-outbox", lambda: purge(pool), every_s=3600),
        ],
        heartbeat=os.environ.get("WORKER_HEARTBEAT"),  # set in Kubernetes for the liveness probe
    )


if __name__ == "__main__":
    main()
