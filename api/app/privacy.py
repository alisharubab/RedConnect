"""Phone numbers: normalisation, masking and log redaction (BR-08, FR-604, TRD section 11).

`mask_phone` is the single place that decides what a non-accepted viewer may see. Every serializer
that outputs a donor phone goes through `phone_for_viewer`, which only reveals the number when that
donor accepted that request.
"""

from __future__ import annotations

import re

_PHONE_IN_TEXT = re.compile(r"(?<!\d)(?:\+?92|0)?[\s-]?3\d{2}[\s-]?\d{7}(?!\d)")


def normalize_phone(raw: str) -> str | None:
    """Pakistani mobile numbers to E.164 (+923XXXXXXXXX). None when it is not one."""
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("0092"):
        digits = digits[4:]
    elif digits.startswith("92"):
        digits = digits[2:]
    elif digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits.startswith("3"):
        return "+92" + digits
    return None


def mask_phone(phone: str | None) -> str | None:
    """+923001234567 -> '+92 3** *** *67'. Shows the shape, hides the number."""
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)
    tail = digits[-2:] if len(digits) >= 2 else "**"
    return f"+92 3** *** *{tail}"


def phone_for_viewer(phone: str | None, revealed: bool) -> str | None:
    """The raw number only when this viewer is entitled to it (donor accepted this request)."""
    return phone if revealed else mask_phone(phone)


def redact_phones(text: str) -> str:
    """For logs and AI trace excerpts: any phone-like run becomes '+92...<last two digits>'."""

    def _sub(m: re.Match[str]) -> str:
        d = re.sub(r"\D", "", m.group())
        return f"+92***{d[-2:]}"

    return _PHONE_IN_TEXT.sub(_sub, text)
