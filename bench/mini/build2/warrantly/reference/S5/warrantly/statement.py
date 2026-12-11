"""F17: a customer's monthly statement."""
import re
from decimal import Decimal
from typing import Any

from warrantly.errors import WarrantlyError
from warrantly.money import fmt
from warrantly.regions import customer_of
from warrantly.tickets import number

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


def statement(data: dict[str, Any], customer_id: str, month: str) -> list[str]:
    if not _MONTH.match(month):
        raise WarrantlyError(f"bad month: {month}")
    serials = {u["serial"] for u in data["units"] if customer_of(u) == customer_id}
    if not serials:
        raise WarrantlyError(f"unknown customer {customer_id}")
    rows = []
    for ticket in data["tickets"]:
        amount = Decimal(ticket.get("charge", "0"))
        if ticket["serial"] in serials and ticket["status"] in ("closed", "cancelled") \
                and ticket["changed"].startswith(month) and amount > 0:
            rows.append((ticket["changed"], 0, number(ticket["id"]), ticket["id"], amount))
    for extension in data["extensions"]:
        if extension["serial"] in serials and extension["day"].startswith(month):
            rows.append((extension["day"], 1, extension["serial"], f"extension {extension['serial']}",
                         Decimal(extension["price"])))
    rows.sort(key=lambda row: row[:3])
    lines = [f"{day} | {label} | {fmt(amount)}" for day, _, _, label, amount in rows]
    total = sum((row[4] for row in rows), Decimal("0"))
    return lines + [f"total {fmt(total)}"]
