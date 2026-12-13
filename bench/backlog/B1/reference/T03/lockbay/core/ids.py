"""Validation of identifiers and free text typed on the command line."""
from __future__ import annotations

import re

from lockbay.core.errors import BadInput

UNIT_ID = re.compile(r"^[A-Z][0-9]{2,4}$")
TENANT_ID = re.compile(r"^[a-z][a-z0-9-]{1,19}$")
PROMO_CODE = re.compile(r"^[A-Z0-9]{3,12}$")
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE = re.compile(r"^\+?[0-9][0-9 -]{5,18}[0-9]$")
GATE_CODE = re.compile(r"^[0-9]{6}$")


def unit_id(text: str) -> str:
    """Unit ids are one capital letter (the building row) and 2 to 4 digits, e.g. B104."""
    value = (text or "").strip().upper()
    if not UNIT_ID.match(value):
        raise BadInput(f"bad unit id: {text!r}")
    return value


def tenant_id(text: str) -> str:
    """Tenant ids are 2 to 20 lowercase letters, digits or dashes, starting with a letter."""
    value = (text or "").strip()
    if not TENANT_ID.match(value):
        raise BadInput(f"bad tenant id: {text!r}")
    return value


def promo_code(text: str) -> str:
    value = (text or "").strip().upper()
    if not PROMO_CODE.match(value):
        raise BadInput(f"bad promotion code: {text!r}")
    return value


def email(text: str) -> str:
    value = (text or "").strip().lower()
    if not EMAIL.match(value):
        raise BadInput(f"bad email: {text!r}")
    return value


def phone(text: str | None) -> str | None:
    if text is None or not text.strip():
        return None
    value = text.strip()
    if not PHONE.match(value):
        raise BadInput(f"bad phone: {text!r}")
    return value


def gate_code(text: str) -> str:
    value = (text or "").strip()
    if not GATE_CODE.match(value):
        raise BadInput(f"bad gate code: {text!r}")
    return value


def name(text: str, what: str = "name", limit: int = 60) -> str:
    """Free text that must not be blank; inner runs of spaces are collapsed."""
    value = " ".join((text or "").split())
    if not value:
        raise BadInput(f"{what} must not be blank")
    if len(value) > limit:
        raise BadInput(f"{what} is longer than {limit} characters")
    return value


def positive_int(text: str, what: str) -> int:
    if text is None or not re.fullmatch(r"\d+", str(text).strip()):
        raise BadInput(f"bad {what}: {text!r}")
    value = int(text)
    if value <= 0:
        raise BadInput(f"{what} must be more than 0")
    return value
