"""F12: buying extra months of coverage."""
from datetime import date
from decimal import Decimal
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.money import fmt
from warrantly.regions import region_of, with_tax
from warrantly.units import check_after_sale, coverage_end, find_unit

PRICE_PER_MONTH = Decimal("8.00")


def extension_price(data: dict[str, Any], unit: dict[str, Any], months: int) -> Decimal:
    return with_tax(PRICE_PER_MONTH * months, region_of(unit))


def check_allowed(data: dict[str, Any], unit: dict[str, Any], months: int, day: date) -> None:
    if day > coverage_end(data, unit):
        raise WarrantlyError(f"{unit['serial']} is not covered on {day.isoformat()}", 4)


def extend(data: dict[str, Any], serial: str, months_text: str, day: date) -> str:
    unit = find_unit(data, serial)
    if not months_text.isdigit() or not 1 <= int(months_text) <= 24:
        raise WarrantlyError(f"months must be a whole number from 1 to 24: {months_text}")
    months = int(months_text)
    check_after_sale(unit, day)
    check_allowed(data, unit, months, day)
    price = extension_price(data, unit, months)
    data["extensions"].append({"serial": serial, "months": months, "day": day.isoformat(),
                               "price": fmt(price)})
    return f"{serial} covered until {coverage_end(data, unit).isoformat()}, paid {fmt(price)}"
