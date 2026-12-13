"""F8: the free-parts allowance of a unit under warranty."""
from decimal import Decimal
from typing import Any

from warrantly.units import find_unit

FREE_PARTS = 3


def counts_for_quota(ticket: dict[str, Any]) -> bool:
    return ticket["warranty"] == "in" and ticket["status"] != "cancelled"


def _quota_uses(data: dict[str, Any], serial: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    pairs = [(t, u) for t in data["tickets"] if t["serial"] == serial and counts_for_quota(t)
             for u in t["uses"]]
    return sorted(pairs, key=lambda pair: pair[1]["seq"])


def charged_quantities(data: dict[str, Any], ticket: dict[str, Any]) -> list[tuple[str, int]]:
    """(part, quantity beyond the allowance) for each use on this ticket, in order of use."""
    left = FREE_PARTS
    charged = []
    for owner, use in _quota_uses(data, ticket["serial"]):
        free = min(left, use["qty"])
        left -= free
        if owner is ticket and use["qty"] > free:
            charged.append((use["part"], use["qty"] - free))
    return charged


def free_left(data: dict[str, Any], serial: str) -> str:
    find_unit(data, serial)
    used = sum(u["qty"] for _, u in _quota_uses(data, serial))
    return f"{max(0, FREE_PARTS - used)} free parts left"


def beyond_allowance(data: dict[str, Any], ticket: dict[str, Any], price) -> Decimal:
    return sum((price(data, part) * qty for part, qty in charged_quantities(data, ticket)), Decimal("0"))
