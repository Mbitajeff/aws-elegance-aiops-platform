from datetime import UTC, datetime, timedelta

import pytest

from app import tokens

NEW = {"name": "Achieng Otieno", "email": "Achieng@Example.com", "password": "nairobi nights 2026"}


def test_sign_up_sign_in_and_me(client):
    r = client.post("/api/users", json=NEW)
    assert r.status_code == 201 and r.json()["user"]["email"] == "achieng@example.com"
    s = client.post("/api/users/sessions", json={"email": "ACHIENG@example.com", "password": NEW["password"]})
    assert s.status_code == 200
    me = client.get("/api/users/me", headers={"Authorization": f"Bearer {s.json()['token']}"})
    assert me.json()["name"] == "Achieng Otieno" and "password_hash" not in me.text


def test_duplicate_email_and_weak_password(client):
    client.post("/api/users", json=NEW)
    assert client.post("/api/users", json=NEW).status_code == 409
    assert client.post("/api/users", json={**NEW, "email": "x@example.com", "password": "short"}).status_code == 422


def test_wrong_password_and_unknown_email_look_the_same(client):
    client.post("/api/users", json=NEW)
    a = client.post("/api/users/sessions", json={"email": NEW["email"], "password": "wrong password!!"})
    b = client.post("/api/users/sessions", json={"email": "ghost@example.com", "password": "wrong password!!"})
    assert a.status_code == b.status_code == 401 and a.json() == b.json()


def test_tokens(client, monkeypatch):
    assert client.get("/api/users/me").status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": "Bearer junk"}).status_code == 401
    old = tokens.issue("u1", now=datetime.now(UTC) - timedelta(hours=2))
    with pytest.raises(tokens.InvalidToken):
        tokens.verify(old)
    monkeypatch.setenv("TOKEN_SIGNING_KEY", "short")
    with pytest.raises(RuntimeError):
        tokens.issue("u1")
