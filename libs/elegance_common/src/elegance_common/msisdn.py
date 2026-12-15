"""Kenyan mobile number (MSISDN) handling.

Kenyan mobile numbers are 254 + 9 digits, where the national part starts with
7 (07xx) or 1 (01xx, newer Safaricom and Airtel ranges). People type them in
many shapes: "0712 345 678", "+254712345678", "254-712-345-678", "712345678".

Under the Kenya Data Protection Act 2019 a phone number is personal data, so
this module also masks numbers for display and redacts them from free text
(log lines, error messages) before they leave the process.
"""

from __future__ import annotations

import re

_SEPARATORS = re.compile(r"[\s\-().]")
_NATIONAL = re.compile(r"^[17]\d{8}$")

# Matches a Kenyan mobile number inside free text. The (?<!\w) / (?!\w) guards
# stop us matching digits that are part of a UUID or a longer reference, while
# still catching numbers next to punctuation such as "phone=0712345678,".
_IN_TEXT = re.compile(r"(?<![\w+])(?:\+?254|0)?[17]\d{8}(?!\w)")


class InvalidMsisdn(ValueError):
    """Raised when input cannot be interpreted as a Kenyan mobile number."""


def normalize_msisdn(raw: str) -> str:
    """Return the number in international form, e.g. ``254712345678``.

    Raises:
        InvalidMsisdn: if the input is not a Kenyan mobile number.
    """
    if not isinstance(raw, str):
        raise InvalidMsisdn("MSISDN must be a string")
    digits = _SEPARATORS.sub("", raw.strip())
    if digits.startswith("+"):
        digits = digits[1:]
    if digits.startswith("254"):
        national = digits[3:]
    elif digits.startswith("0"):
        national = digits[1:]
    else:
        national = digits
    if not _NATIONAL.match(national):
        raise InvalidMsisdn("not a Kenyan mobile number")
    return "254" + national


def mask_msisdn(raw: str) -> str:
    """Mask a number for logs and UIs: ``254712345678`` -> ``2547******78``.

    Invalid input is fully masked rather than echoed back.
    """
    try:
        n = normalize_msisdn(raw)
    except InvalidMsisdn:
        return "***"
    return n[:4] + "*" * 6 + n[-2:]


def redact_msisdns(text: str) -> str:
    """Replace every Kenyan mobile number found in ``text`` with its mask."""
    return _IN_TEXT.sub(lambda m: mask_msisdn(m.group(0)), text)
