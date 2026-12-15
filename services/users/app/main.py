"""users: sign-up, sign-in and profiles. Phase 0 ships password handling; accounts arrive in Phase 1."""

from __future__ import annotations

from fastapi import HTTPException

from elegance_common import create_app

app = create_app("users")


@app.post("/api/users", status_code=201)
async def sign_up() -> None:
    raise HTTPException(501, "accounts arrive in Phase 1")
