"""Money is kept as an integer number of cents everywhere.

Amounts typed by a user are decimal strings with at most two decimals ("12", "12.5", "12.50").
Amounts are shown with exactly two decimals and no thousands separator ("1250.00", "-4.25").
Every percentage and proration is rounded half up to the cent (0.5 cent goes up).
"""
from __future__ import annotations

import re
from fractions import Fraction

from lockbay.core.errors import BadInput

_AMOUNT = re.compile(r"^(\d{1,7})(?:\.(\d{1,2}))?$")


def parse_amount(text: str, *, allow_zero: bool = False) -> int:
    """Parse a user amount into cents. Negative amounts and more than two decimals are refused."""
    if text is None:
        raise BadInput("amount is missing")
    match = _AMOUNT.match(text.strip())
    if not match:
        raise BadInput(f"bad amount: {text!r}")
    whole, frac = match.group(1), match.group(2) or ""
    cents = int(whole) * 100 + int(frac.ljust(2, "0") or "0")
    if cents == 0 and not allow_zero:
        raise BadInput("amount must be more than 0")
    return cents


def fmt(cents: int) -> str:
    """Format cents as a plain decimal with two places."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def round_half_up(value: Fraction) -> int:
    """Round a non-negative or negative fraction of cents half away from zero."""
    if value < 0:
        return -round_half_up(-value)
    whole = value.numerator // value.denominator
    rest = value - whole
    return whole + 1 if rest >= Fraction(1, 2) else whole


def round_down(value: Fraction) -> int:
    """Truncate a fraction of cents toward zero."""
    if value < 0:
        return -round_down(-value)
    return value.numerator // value.denominator


def percent_of(cents: int, percent: int | Fraction) -> int:
    """percent% of an amount, rounded half up to the cent."""
    return round_half_up(Fraction(cents) * Fraction(percent) / 100)


def prorate(cents: int, days_used: int, days_in_period: int) -> int:
    """The share of a monthly amount for days_used of days_in_period, rounded half up."""
    if days_in_period <= 0:
        raise ValueError("days_in_period must be positive")
    if days_used >= days_in_period:
        return cents
    return round_half_up(Fraction(cents * days_used, days_in_period))


def total(amounts) -> int:
    """Sum of cents, ignoring None."""
    return sum(a for a in amounts if a)


def parse_percent(text: str, *, low: int = 1, high: int = 100) -> int:
    """A whole percentage between low and high inclusive."""
    if text is None or not re.fullmatch(r"\d{1,3}", text.strip()):
        raise BadInput(f"bad percentage: {text!r}")
    value = int(text)
    if not low <= value <= high:
        raise BadInput(f"percentage must be between {low} and {high}")
    return value
