"""F2 and F3: sold units and their coverage window."""
from datetime import date, timedelta
from typing import Any

from warrantly.dates import end_after, parse_day
from warrantly.errors import WarrantlyError
from warrantly.models import find_model


def find_unit(data: dict[str, Any], serial: str) -> dict[str, Any]:
    for unit in data["units"]:
        if unit["serial"] == serial:
            return unit
    raise WarrantlyError(f"unknown unit {serial}")


def sold_day(unit: dict[str, Any]) -> date:
    return parse_day(unit["sold"])


def original_end(data: dict[str, Any], unit: dict[str, Any]) -> date:
    months = find_model(data, unit["model"])["months"]
    return end_after(sold_day(unit), months)


def coverage_end(data: dict[str, Any], unit: dict[str, Any]) -> date:
    """Last covered day, with every extension bought for the unit."""
    end = original_end(data, unit)
    for extension in data["extensions"]:
        if extension["serial"] == unit["serial"]:
            end = end_after(end + timedelta(days=1), extension["months"])
    return end


def sell(data: dict[str, Any], serial: str, model: str, customer: str, day: date) -> str:
    if not serial.strip() or not customer.strip():
        raise WarrantlyError("serial and customer must not be blank")
    find_model(data, model)
    if any(u["serial"] == serial for u in data["units"]):
        raise WarrantlyError(f"unit {serial} already sold")
    unit = {"serial": serial, "model": model, "customer": customer, "sold": day.isoformat()}
    data["units"].append(unit)
    return f"{serial} covered until {coverage_end(data, unit).isoformat()}"


def check_after_sale(unit: dict[str, Any], day: date) -> None:
    if day < sold_day(unit):
        raise WarrantlyError(f"{unit['serial']} was not sold yet on {day.isoformat()}")


def coverage(data: dict[str, Any], serial: str, day: date) -> str:
    unit = find_unit(data, serial)
    check_after_sale(unit, day)
    end = coverage_end(data, unit)
    if day > end:
        return "not covered"
    return f"covered, {(end - day).days} days left"
