"""notifications: tells shoppers about their orders.

Listens for order.placed and sends a confirmation. Phase 1 logs the message
(phone number masked); an SMS or email provider plugs in here later.
Delivery of events is at-least-once; a rare duplicate confirmation is harmless.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Depends

from app.messages import order_confirmation
from elegance_common import create_app
from elegance_common.events import Event, require_internal_token

app = create_app("notifications")
log = logging.getLogger("notifications")


@app.post("/internal/events", dependencies=[Depends(require_internal_token)], include_in_schema=False)
def consume(event: dict[str, Any]) -> dict[str, str]:
    try:
        ev = Event.from_dict(event)
    except (KeyError, ValueError, TypeError):
        return {"result": "malformed"}
    if ev.type != "order.placed":
        return {"result": "ignored"}
    p = ev.payload
    text = order_confirmation(
        first_name=p.get("first_name", "there"),
        order_ref=p["ref"],
        items=p.get("item_count", 1),
        total_kes=p["total_kes"],
    )
    log.info("order confirmation sent", extra={"order_ref": p["ref"], "to": p.get("phone_masked", ""), "text": text})
    return {"result": "sent"}
