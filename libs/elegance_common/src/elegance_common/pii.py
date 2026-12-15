"""Field-level protection for personal data (Kenya DPA 2019).

* ``encrypt`` / ``decrypt``: AES-256-GCM with a key id, so keys can rotate.
* ``lookup_hash``: keyed HMAC-SHA256, so we can find "all orders for this
  phone" without storing the phone in the clear.

Phase 1 reads keys from the environment (a Kubernetes Secret). Phase 2 swaps
in KMS-generated data keys behind the same interface.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from elegance_common.msisdn import normalize_msisdn


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def new_key() -> str:
    """Generate a key suitable for PII_ENC_KEY or PII_HASH_KEY."""
    return _b64e(secrets.token_bytes(32))


class PiiCipher:
    def __init__(self, enc_key: str, hash_key: str, key_id: str = "local-1") -> None:
        self._aead = AESGCM(_b64d(enc_key))
        self._hash_key = _b64d(hash_key)
        self.key_id = key_id
        if ":" in key_id:
            raise ValueError("key_id must not contain ':'")

    @classmethod
    def from_env(cls) -> PiiCipher:
        return cls(os.environ["PII_ENC_KEY"], os.environ["PII_HASH_KEY"], os.environ.get("PII_KEY_ID", "local-1"))

    def encrypt(self, plaintext: str, *, purpose: str) -> str:
        nonce = secrets.token_bytes(12)
        ct = self._aead.encrypt(nonce, plaintext.encode(), purpose.encode())
        return f"{self.key_id}:{_b64e(nonce)}:{_b64e(ct)}"

    def decrypt(self, token: str, *, purpose: str) -> str:
        key_id, nonce, ct = token.split(":")
        if key_id != self.key_id:
            raise ValueError(f"unknown key id {key_id}")
        return self._aead.decrypt(_b64d(nonce), _b64d(ct), purpose.encode()).decode()

    def lookup_hash(self, msisdn: str) -> str:
        return hmac.new(self._hash_key, normalize_msisdn(msisdn).encode(), hashlib.sha256).hexdigest()
