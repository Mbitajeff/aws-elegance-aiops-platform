import pytest
from cryptography.exceptions import InvalidTag

from elegance_common.pii import PiiCipher, new_key


@pytest.fixture
def cipher():
    return PiiCipher(new_key(), new_key(), "k1")


def test_roundtrip_and_ciphertext_hides_number(cipher):
    token = cipher.encrypt("254712345678", purpose="msisdn")
    assert "254712345678" not in token and token.startswith("k1:")
    assert cipher.decrypt(token, purpose="msisdn") == "254712345678"


def test_same_input_encrypts_differently(cipher):
    assert cipher.encrypt("x", purpose="msisdn") != cipher.encrypt("x", purpose="msisdn")


def test_purpose_is_bound(cipher):
    token = cipher.encrypt("254712345678", purpose="msisdn")
    with pytest.raises(InvalidTag):
        cipher.decrypt(token, purpose="email")


def test_lookup_hash_normalises_and_is_keyed(cipher):
    assert cipher.lookup_hash("0712345678") == cipher.lookup_hash("+254 712 345 678")
    other = PiiCipher(new_key(), new_key())
    assert cipher.lookup_hash("0712345678") != other.lookup_hash("0712345678")


def test_unknown_key_id_rejected(cipher):
    token = cipher.encrypt("x", purpose="p")
    with pytest.raises(ValueError):
        PiiCipher(new_key(), new_key(), "k2").decrypt(token, purpose="p")
