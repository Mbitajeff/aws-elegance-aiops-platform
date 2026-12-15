"""Short-lived sign-in tokens (JWT, HS256). Phase 2 moves the key into Secrets Manager."""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

import jwt

ISSUER = "elegance-users"
TTL = timedelta(hours=1)


class InvalidToken(Exception):
    pass


def _key() -> str:
    key = os.environ.get("TOKEN_SIGNING_KEY", "")
    if len(key) < 32:
        raise RuntimeError("TOKEN_SIGNING_KEY must be set (32+ characters)")
    return key


def issue(user_id: str, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    return jwt.encode({"sub": user_id, "iss": ISSUER, "iat": now, "exp": now + TTL}, _key(), algorithm="HS256")


def verify(token: str) -> str:
    try:
        claims = jwt.decode(token, _key(), algorithms=["HS256"], issuer=ISSUER, options={"require": ["exp", "sub"]})
    except jwt.PyJWTError as exc:
        raise InvalidToken(str(exc)) from None
    return claims["sub"]
