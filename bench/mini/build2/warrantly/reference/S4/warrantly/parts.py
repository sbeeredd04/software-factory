"""F6: the parts list and parts used on a ticket."""
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.money import fmt, parse_price
from warrantly.tickets import find_ticket


def add_part(data: dict[str, Any], part: str, price: str) -> str:
    if not part.strip():
        raise WarrantlyError("part id must not be blank")
    amount = parse_price(price)
    if any(p["part"] == part for p in data["parts"]):
        raise WarrantlyError(f"part {part} already exists")
    data["parts"].append({"part": part, "price": fmt(amount)})
    return f"part {part} added"


def use_part(data: dict[str, Any], ticket_id: str, part: str, qty: str) -> str:
    ticket = find_ticket(data, ticket_id)
    if not any(p["part"] == part for p in data["parts"]):
        raise WarrantlyError(f"unknown part {part}")
    if not qty.isdigit() or int(qty) < 1:
        raise WarrantlyError(f"bad quantity: {qty}")
    if ticket["status"] != "diagnosed":
        raise WarrantlyError(f"{ticket_id} is {ticket['status']}: parts are used once diagnosed", 4)
    data["seq"] += 1
    ticket["uses"].append({"part": part, "qty": int(qty), "seq": data["seq"]})
    return f"{ticket_id} uses {int(qty)} x {part}"
