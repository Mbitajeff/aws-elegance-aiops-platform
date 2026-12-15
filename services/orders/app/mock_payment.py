"""A mock payment provider with dials, for the platform to have something to break.

Elegance's checkout is deliberately simple: no real payment rail. Instead this
provider can be made slow or flaky through two environment variables, so you
can create a realistic incident on purpose and watch the platform (alerts,
traces, Vazi) find it:

    MOCK_PAYMENT_LATENCY_MS   added delay per charge, default 150
    MOCK_PAYMENT_FAILURE_RATE share of charges that fail, 0.0 to 1.0, default 0.0
"""

from __future__ import annotations

import os
import random
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass


class PaymentDeclined(Exception):
    pass


class PaymentTimeout(Exception):
    pass


@dataclass(frozen=True)
class Dials:
    latency_ms: int = 150
    failure_rate: float = 0.0
    timeout_ms: int = 3000

    def __post_init__(self) -> None:
        if not 0.0 <= self.failure_rate <= 1.0:
            raise ValueError("failure_rate must be between 0 and 1")
        if self.latency_ms < 0 or self.timeout_ms <= 0:
            raise ValueError("latency and timeout must be positive")

    @classmethod
    def from_env(cls) -> Dials:
        return cls(
            latency_ms=int(os.environ.get("MOCK_PAYMENT_LATENCY_MS", "150")),
            failure_rate=float(os.environ.get("MOCK_PAYMENT_FAILURE_RATE", "0.0")),
            timeout_ms=int(os.environ.get("MOCK_PAYMENT_TIMEOUT_MS", "3000")),
        )


class MockPaymentProvider:
    def __init__(
        self, dials: Dials, rng: random.Random | None = None, sleep: Callable[[float], None] = time.sleep
    ) -> None:
        self.dials = dials
        self.rng = rng or random.Random()  # noqa: S311 - simulation, not security
        self.sleep = sleep

    def charge(self, amount_kes: int) -> str:
        """Return a payment reference, or raise PaymentDeclined / PaymentTimeout."""
        if amount_kes <= 0:
            raise ValueError("amount must be positive")
        if self.dials.latency_ms > self.dials.timeout_ms:
            self.sleep(self.dials.timeout_ms / 1000)
            raise PaymentTimeout(f"payment provider timeout after {self.dials.timeout_ms} ms")
        self.sleep(self.dials.latency_ms / 1000)
        if self.rng.random() < self.dials.failure_rate:
            raise PaymentDeclined("payment declined by provider")
        return f"MOCK-{uuid.uuid4().hex[:10].upper()}"
