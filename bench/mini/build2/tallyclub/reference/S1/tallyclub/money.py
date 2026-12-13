"""Money: whole cents inside the tool, two-decimal text outside it."""
from decimal import Decimal, InvalidOperation

from tallyclub.errors import ClubError

CENT = Decimal("0.01")


def parse_amount(text: str) -> int:
    """A positive amount in whole cents, as typed at the desk."""
    try:
        value = Decimal(text)
        exact = value.is_finite() and value == value.quantize(CENT)
    except InvalidOperation:
        exact = False
    if not exact or value <= 0:
        raise ClubError(f"not a positive amount in whole cents: {text!r}")
    return int(value * 100)


def fmt(cents: int) -> str:
    """Cents as text with two decimals, a minus sign when negative."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{whole}.{part:02d}"


def share(cents: int, numerator: int, denominator: int) -> int:
    """cents * numerator / denominator, rounded to the cent with halves going up."""
    whole, rest = divmod(cents * numerator, denominator)
    return whole + (1 if 2 * rest >= denominator else 0)


def half(cents: int) -> int:
    """Half an amount, rounded to the cent with halves going up."""
    return share(cents, 1, 2)
