"""F9: tickets that wait too long since their last move."""
from datetime import date
from typing import Any

from warrantly.dates import parse_day
from warrantly.tickets import number

LIMITS = {"open": 5, "diagnosed": 5, "repaired": 3}


def limit_for(data: dict[str, Any], ticket: dict[str, Any]) -> int:
    return LIMITS[ticket["status"]]


def escalations(data: dict[str, Any], day: date) -> list[str]:
    rows = []
    for ticket in data["tickets"]:
        if ticket["status"] not in LIMITS:
            continue
        waited = (day - parse_day(ticket["changed"])).days
        if waited > limit_for(data, ticket):
            rows.append((waited, ticket["id"]))
    rows.sort(key=lambda row: (-row[0], number(row[1])))
    return [f"{tid} | {days} days" for days, tid in rows] or ["no escalations"]
