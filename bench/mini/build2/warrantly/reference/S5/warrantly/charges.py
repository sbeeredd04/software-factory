"""F6 and F11: what the customer pays when a ticket is closed or cancelled."""
from decimal import Decimal
from typing import Any

from warrantly.money import cents
from warrantly.regions import region_of, with_tax
from warrantly.units import find_unit

LABOUR = Decimal("45.00")
LABOUR_SHARE = Decimal("0.15")
DIAGNOSIS_FEE = Decimal("20.00")


def part_price(data: dict[str, Any], part: str) -> Decimal:
    for entry in data["parts"]:
        if entry["part"] == part:
            return Decimal(entry["price"])
    raise KeyError(part)


def parts_total(data: dict[str, Any], ticket: dict[str, Any]) -> Decimal:
    return sum((part_price(data, u["part"]) * u["qty"] for u in ticket["uses"]), Decimal("0"))


def labour(parts: Decimal) -> Decimal:
    return max(LABOUR, cents(parts * LABOUR_SHARE))


def _taxed(data: dict[str, Any], ticket: dict[str, Any], amount: Decimal) -> Decimal:
    return with_tax(amount, region_of(find_unit(data, ticket["serial"])))


def closing_charge(data: dict[str, Any], ticket: dict[str, Any]) -> Decimal:
    return _taxed(data, ticket, _before_tax(data, ticket))


def _before_tax(data: dict[str, Any], ticket: dict[str, Any]) -> Decimal:
    if ticket["warranty"] == "in":
        from warrantly.quota import beyond_allowance

        return beyond_allowance(data, ticket, part_price)
    if ticket["warranty"] == "ext":
        return parts_total(data, ticket)
    parts = parts_total(data, ticket)
    if ticket.get("repeat"):
        return parts
    return parts + labour(parts)


def cancel_charge(data: dict[str, Any], ticket: dict[str, Any], previous: str) -> Decimal:
    if ticket["warranty"] == "out" and previous == "diagnosed" and not ticket.get("repeat"):
        return _taxed(data, ticket, DIAGNOSIS_FEE)
    return Decimal("0")
