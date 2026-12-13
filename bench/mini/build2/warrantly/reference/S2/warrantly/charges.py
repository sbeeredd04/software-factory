"""F6: what the customer pays when a ticket closes."""
from decimal import Decimal
from typing import Any

LABOUR = Decimal("45.00")


def part_price(data: dict[str, Any], part: str) -> Decimal:
    for entry in data["parts"]:
        if entry["part"] == part:
            return Decimal(entry["price"])
    raise KeyError(part)


def parts_total(data: dict[str, Any], ticket: dict[str, Any]) -> Decimal:
    return sum((part_price(data, u["part"]) * u["qty"] for u in ticket["uses"]), Decimal("0"))


def closing_charge(data: dict[str, Any], ticket: dict[str, Any]) -> Decimal:
    if ticket["warranty"] == "in":
        from warrantly.quota import beyond_allowance

        return beyond_allowance(data, ticket, part_price)
    return parts_total(data, ticket) + LABOUR
