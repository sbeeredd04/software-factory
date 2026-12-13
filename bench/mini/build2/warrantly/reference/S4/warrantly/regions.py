"""F13 and F14: regional rules."""
from decimal import Decimal
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.money import cents

DEFAULT = "US"
TAX = {"US": Decimal("0"), "EU": Decimal("0.20"), "AU": Decimal("0.10")}
MIN_MONTHS = {"EU": 24}


def check_region(region: str) -> str:
    if region not in TAX:
        raise WarrantlyError(f"unknown region {region}")
    return region


def region_of(unit: dict[str, Any]) -> str:
    return unit["customer"]["region"]


def customer_of(unit: dict[str, Any]) -> str:
    return unit["customer"]["id"]


def warranty_months(months: int, region: str) -> int:
    return max(months, MIN_MONTHS.get(region, 0))


def with_tax(amount: Decimal, region: str) -> Decimal:
    return amount + cents(amount * TAX[region])
