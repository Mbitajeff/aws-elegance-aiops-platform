"""users: sign-up, sign-in and profiles."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Header, HTTPException
from psycopg.errors import UniqueViolation
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, EmailStr, Field

from app import tokens
from app.passwords import WeakPassword, hash_password, verify_password
from elegance_common.service import create_db_app, get_pool

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"
Pool = Annotated[ConnectionPool, Depends(get_pool)]

# Verifying against a real hash for unknown emails keeps response time the same,
# so the sign-in endpoint does not reveal which emails have accounts.
_DUMMY_HASH = hash_password("timing-equaliser-not-a-password")


class SignUpIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class SignInIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


def _public(row: dict[str, Any]) -> dict[str, Any]:
    return {"id": str(row["id"]), "name": row["name"], "email": row["email"]}


def current_user(pool: Pool, authorization: Annotated[str | None, Header()] = None) -> dict[str, Any]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "sign in required")
    try:
        uid = tokens.verify(authorization.removeprefix("Bearer "))
    except tokens.InvalidToken:
        raise HTTPException(401, "session expired, please sign in again") from None
    with pool.connection() as conn:
        row = conn.execute("SELECT * FROM app_user WHERE id = %s", (uid,)).fetchone()
    if row is None:
        raise HTTPException(401, "account not found")
    return row


CurrentUser = Annotated[dict, Depends(current_user)]


def build_app(pool: ConnectionPool | None = None) -> FastAPI:
    app = create_db_app("users", MIGRATIONS, pool=pool)

    @app.post("/api/users", status_code=201)
    def sign_up(body: SignUpIn, pool: Pool) -> dict[str, Any]:
        try:
            pw = hash_password(body.password)
        except WeakPassword as exc:
            raise HTTPException(422, str(exc)) from None
        try:
            with pool.connection() as conn:
                row = conn.execute(
                    "INSERT INTO app_user (id, email, name, password_hash) VALUES (%s, %s, %s, %s) RETURNING *",
                    (str(uuid.uuid4()), body.email.lower(), body.name.strip(), pw),
                ).fetchone()
        except UniqueViolation:
            raise HTTPException(409, "an account with this email already exists") from None
        return {"user": _public(row), "token": tokens.issue(str(row["id"]))}

    @app.post("/api/users/sessions")
    def sign_in(body: SignInIn, pool: Pool) -> dict[str, Any]:
        with pool.connection() as conn:
            row = conn.execute("SELECT * FROM app_user WHERE email = %s", (body.email.lower(),)).fetchone()
        ok = verify_password(body.password, row["password_hash"] if row else _DUMMY_HASH)
        if not row or not ok:
            raise HTTPException(401, "email or password is incorrect")
        return {"user": _public(row), "token": tokens.issue(str(row["id"]))}

    @app.get("/api/users/me")
    def me(user: CurrentUser) -> dict[str, Any]:
        return _public(user)

    return app


app = build_app()
