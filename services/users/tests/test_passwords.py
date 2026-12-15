import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.passwords import WeakPassword, hash_password, verify_password


def test_roundtrip_and_salted():
    a, b = hash_password("correct horse battery"), hash_password("correct horse battery")
    assert a != b and a.startswith("scrypt$")
    assert verify_password("correct horse battery", a)
    assert not verify_password("correct horse batterY", a)


@pytest.mark.parametrize("pw", ["short", "password123", "Elegance123"])
def test_weak_passwords_rejected(pw):
    with pytest.raises(WeakPassword):
        hash_password(pw)


@pytest.mark.parametrize("stored", ["", "bcrypt$x", "scrypt$1$2", "scrypt$abc$8$1$xx$yy"])
def test_malformed_hash_never_verifies(stored):
    assert not verify_password("anything at all", stored)


def test_api_stub():
    assert TestClient(app).post("/api/users").status_code == 501
