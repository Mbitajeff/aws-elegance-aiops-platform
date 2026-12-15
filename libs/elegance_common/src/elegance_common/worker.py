"""A small loop runner for background work (relays, sweepers, reconcilers).

Each step runs on its own interval. A failing step is logged and retried on
its next tick; it never takes the other steps down. SIGTERM stops the loop
cleanly between steps, which is what Kubernetes sends on rollout.

With ``heartbeat`` set, the loop touches that file on every tick, so a
Kubernetes liveness probe can restart a worker whose loop has hung.
"""

from __future__ import annotations

import logging
import signal
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)


@dataclass
class Step:
    name: str
    fn: Callable[[], object]
    every_s: float
    _next: float = field(default=0.0, repr=False)


def run_forever(
    steps: list[Step],
    *,
    stop: threading.Event | None = None,
    tick_s: float = 0.2,
    heartbeat: str | Path | None = None,
) -> None:
    stop = stop or threading.Event()
    if threading.current_thread() is threading.main_thread():
        signal.signal(signal.SIGTERM, lambda *_: stop.set())
        signal.signal(signal.SIGINT, lambda *_: stop.set())
    log.info("worker started", extra={"steps": [s.name for s in steps]})
    while not stop.is_set():
        now = time.monotonic()
        for step in steps:
            if now >= step._next:
                try:
                    step.fn()
                except Exception:
                    log.exception("worker step failed", extra={"step": step.name})
                step._next = time.monotonic() + step.every_s
        if heartbeat:
            Path(heartbeat).touch()
        stop.wait(tick_s)
    log.info("worker stopped")
