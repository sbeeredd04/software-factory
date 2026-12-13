"""F10: what one customer has with us."""
from datetime import date
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.regions import customer_of, region_of
from warrantly.units import coverage_end, sold_day


def counted(ticket: dict[str, Any]) -> bool:
    return ticket["status"] != "cancelled"


def customer(data: dict[str, Any], customer_id: str, day: date) -> list[str]:
    units = sorted((u for u in data["units"] if customer_of(u) == customer_id),
                   key=lambda u: u["serial"])
    if not units:
        raise WarrantlyError(f"unknown customer {customer_id}")
    lines = []
    for unit in units:
        covered = sold_day(unit) <= day <= coverage_end(data, unit)
        count = sum(1 for t in data["tickets"] if t["serial"] == unit["serial"] and counted(t))
        state = "covered" if covered else "not covered"
        lines.append(f"{unit['serial']} | {unit['model']} | {state} | {count} tickets")
    return lines


ACTIVE = ("open", "diagnosed", "repaired")


def regions(data: dict[str, Any], day: date) -> list[str]:
    by_region: dict[str, list[int]] = {}
    for unit in data["units"]:
        row = by_region.setdefault(region_of(unit), [0, 0, 0])
        row[0] += 1
        row[1] += int(sold_day(unit) <= day <= coverage_end(data, unit))
        row[2] += sum(1 for t in data["tickets"] if t["serial"] == unit["serial"] and t["status"] in ACTIVE)
    return [f"{region} | {n} units | {c} covered | {a} active tickets"
            for region, (n, c, a) in sorted(by_region.items())] or ["no units"]
