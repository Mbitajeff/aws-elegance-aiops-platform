"""notifications: tells shoppers about their orders. Phase 1 consumes order.placed events."""

from __future__ import annotations

from elegance_common import create_app

app = create_app("notifications")
