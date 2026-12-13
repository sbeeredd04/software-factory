"""Money as Decimal, rounded half up to the cent."""
import re
from decimal import ROUND_HALF_UP, Decimal

from warrantly.errors import WarrantlyError

CENT = Decimal("0.01")
_PRICE = re.compile(r"^\d+(\.\d{1,2})?$")


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def fmt(amount: Decimal) -> str:
    return f"{cents(amount):.2f}"


def parse_price(text: str) -> Decimal:
    if not _PRICE.match(text) or Decimal(text) <= 0:
        raise WarrantlyError(f"bad price: {text}")
    return Decimal(text)
