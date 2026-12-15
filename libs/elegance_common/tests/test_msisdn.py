import pytest

from elegance_common.msisdn import InvalidMsisdn, mask_msisdn, normalize_msisdn, redact_msisdns


@pytest.mark.parametrize(
    "raw",
    ["0712345678", "+254712345678", "254712345678", "712345678", "0712 345 678", "254-712-345-678", " (0712) 345678 "],
)
def test_normalizes_common_shapes(raw):
    assert normalize_msisdn(raw) == "254712345678"


def test_accepts_01xx_ranges():
    assert normalize_msisdn("0110123456") == "254110123456"


@pytest.mark.parametrize("raw", ["", "0812345678", "07123", "25571234567", "07123456789", "abc", "+1 415 555 0100"])
def test_rejects_non_kenyan_mobile(raw):
    with pytest.raises(InvalidMsisdn):
        normalize_msisdn(raw)


def test_rejects_non_string():
    with pytest.raises(InvalidMsisdn):
        normalize_msisdn(712345678)  # type: ignore[arg-type]


def test_mask_keeps_only_prefix_and_last_two():
    assert mask_msisdn("0712345678") == "2547******78"


def test_mask_never_echoes_invalid_input():
    assert mask_msisdn("not-a-number") == "***"


def test_redacts_numbers_inside_text():
    text = "STK push to 0712345678 failed; retry +254110123456, phone=254799000111."
    assert redact_msisdns(text) == ("STK push to 2547******78 failed; retry 2541******56, phone=2547******11.")


def test_redaction_leaves_uuids_and_amounts_alone():
    text = "order 3f2a9c1e-7b4d-4e1a-9c71-a712345678bc amount=1500 ref=QWE1234567"
    assert redact_msisdns(text) == text
