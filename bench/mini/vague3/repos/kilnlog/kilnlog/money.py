"""Money helpers. Every amount in kilnlog is a whole number of cents."""

from __future__ import annotations


def percent_of(cents: int, percent: int) -> int:
    """percent of cents, rounded half up to a whole cent."""
    if cents < 0 or percent < 0:
        raise ValueError("percent_of takes non-negative numbers")
    return (cents * percent + 50) // 100


def money(cents: int) -> str:
    """750 -> '7.50'."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"


def parse_money(text: str) -> int:
    """'7.50' -> 750."""
    whole, _, frac = text.strip().partition(".")
    if not whole.isdigit() or (frac and (not frac.isdigit() or len(frac) > 2)):
        raise ValueError(f"bad amount {text!r}")
    return int(whole) * 100 + int(frac.ljust(2, "0") or 0)
