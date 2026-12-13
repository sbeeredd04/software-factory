"""Money is kept in whole cents and printed with two decimals."""
import re
from decimal import Decimal, InvalidOperation

from clinicq.errors import ClinicError

_AMOUNT = re.compile(r"\d+(\.\d{1,2})?")


def fmt(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    value = abs(cents)
    return f"{sign}{value // 100}.{value % 100:02d}"


def parse_amount(text: str) -> int:
    """A positive amount typed at the desk, at most two decimals."""
    if not _AMOUNT.fullmatch(text):
        raise ClinicError(f"not an amount: {text}")
    whole, _, frac = text.partition(".")
    cents = int(whole) * 100 + int((frac + "00")[:2])
    if cents <= 0:
        raise ClinicError("the amount must be positive")
    return cents


def parse_stored(text: str) -> int:
    """An amount as written in the data file, for example "80.00"."""
    try:
        return int((Decimal(str(text)) * 100).to_integral_value())
    except InvalidOperation:
        raise ClinicError(f"bad amount in data file: {text}") from None


def percent(cents: int, pct: int) -> int:
    """pct percent of an amount, rounded to the cent, halves rounded up."""
    return (cents * pct + 50) // 100
