"""Money helpers. Every amount in plotshare is a whole number of cents."""

from __future__ import annotations


def percent_of(cents: int, percent: int) -> int:
    """percent of cents, rounded half up to a whole cent."""
    if cents < 0 or percent < 0:
        raise ValueError("percent_of takes non-negative numbers")
    return (cents * percent + 50) // 100


def money(cents: int) -> str:
    """12345 -> '123.45', -5 -> '-0.05'."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100}.{cents % 100:02d}"
