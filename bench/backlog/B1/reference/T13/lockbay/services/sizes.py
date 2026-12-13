"""Size classes. A unit's class follows from its floor area in square feet:

    S   under 50
    M   50 to 99
    L   100 to 199
    XL  200 and over
"""
from __future__ import annotations

import re

from lockbay.core.errors import BadInput

CLASSES = ("S", "M", "L", "XL")
_DIMS = re.compile(r"^(\d{1,2})x(\d{1,2})$")


def parse_dims(text: str) -> tuple[int, int]:
    """WIDTHxDEPTH in whole feet, each from 1 to 50 ("5x10")."""
    match = _DIMS.match((text or "").strip().lower())
    if not match:
        raise BadInput(f"bad dimensions: {text!r}")
    width, depth = int(match.group(1)), int(match.group(2))
    if not (1 <= width <= 50 and 1 <= depth <= 50):
        raise BadInput(f"dimensions out of range: {text!r}")
    return width, depth


def class_for_area(area: int) -> str:
    if area < 50:
        return "S"
    if area < 100:
        return "M"
    if area < 200:
        return "L"
    return "XL"


def parse_class(text: str) -> str:
    value = (text or "").strip().upper()
    if value not in CLASSES:
        raise BadInput(f"bad size class: {text!r}")
    return value


def order(size: str) -> int:
    return CLASSES.index(size) if size in CLASSES else len(CLASSES)
