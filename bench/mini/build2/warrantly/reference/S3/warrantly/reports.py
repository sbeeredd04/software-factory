"""F10: what one customer has with us."""
from datetime import date
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.units import coverage_end, sold_day


def counted(ticket: dict[str, Any]) -> bool:
    return ticket["status"] != "cancelled"


def customer(data: dict[str, Any], customer_id: str, day: date) -> list[str]:
    units = sorted((u for u in data["units"] if u["customer"] == customer_id),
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
