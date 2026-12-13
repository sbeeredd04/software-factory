"""F12: buying extra months of coverage."""
from datetime import date
from decimal import Decimal
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.money import fmt
from warrantly.regions import region_of, with_tax
from warrantly.units import check_after_sale, coverage_end, find_unit

PRICE_PER_MONTH = Decimal("8.00")
WINDOW_DAYS = 90
MAX_MONTHS = 24


def extension_price(data: dict[str, Any], unit: dict[str, Any], months: int) -> Decimal:
    return with_tax(PRICE_PER_MONTH * months, region_of(unit))


def check_allowed(data: dict[str, Any], unit: dict[str, Any], months: int, day: date) -> None:
    end = coverage_end(data, unit)
    if day > end:
        raise WarrantlyError(f"{unit['serial']} is not covered on {day.isoformat()}", 4)
    if (end - day).days >= WINDOW_DAYS:
        raise WarrantlyError("extensions are sold in the last 90 days of coverage", 4)
    bought = sum(e["months"] for e in data["extensions"] if e["serial"] == unit["serial"])
    if bought + months > MAX_MONTHS:
        raise WarrantlyError(f"{unit['serial']} would pass {MAX_MONTHS} extended months", 4)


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
