"""F2 and F3: sold units and their coverage window."""
from datetime import date, timedelta
from typing import Any

from warrantly.dates import end_after, parse_day
from warrantly.errors import WarrantlyError
from warrantly.models import find_model
from warrantly.regions import DEFAULT, check_region, customer_of, region_of, warranty_months


def find_unit(data: dict[str, Any], serial: str) -> dict[str, Any]:
    for unit in data["units"]:
        if unit["serial"] == serial:
            return unit
    raise WarrantlyError(f"unknown unit {serial}")


def sold_day(unit: dict[str, Any]) -> date:
    return parse_day(unit["sold"])


def original_end(data: dict[str, Any], unit: dict[str, Any]) -> date:
    months = warranty_months(find_model(data, unit["model"])["months"], region_of(unit))
    return end_after(sold_day(unit), months)


def coverage_end(data: dict[str, Any], unit: dict[str, Any]) -> date:
    """Last covered day, with every extension bought for the unit."""
    end = original_end(data, unit)
    for extension in data["extensions"]:
        if extension["serial"] == unit["serial"]:
            end = end_after(end + timedelta(days=1), extension["months"])
    return end


def _region_for(data: dict[str, Any], customer: str, region: str | None) -> str:
    known = {region_of(u) for u in data["units"] if customer_of(u) == customer}
    if region is not None:
        check_region(region)
    if not known:
        return region or DEFAULT
    current = known.pop()
    if region is not None and region != current:
        raise WarrantlyError(f"customer {customer} is in region {current}")
    return current


def sell(data: dict[str, Any], serial: str, model: str, customer: str, day: date,
         region: str | None = None) -> str:
    if not serial.strip() or not customer.strip():
        raise WarrantlyError("serial and customer must not be blank")
    find_model(data, model)
    if any(u["serial"] == serial for u in data["units"]):
        raise WarrantlyError(f"unit {serial} already sold")
    home = _region_for(data, customer, region)
    unit = {"serial": serial, "model": model, "customer": {"id": customer, "region": home},
            "sold": day.isoformat()}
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
    label = "covered (extended)" if day > original_end(data, unit) else "covered"
    return f"{label}, {(end - day).days} days left"
