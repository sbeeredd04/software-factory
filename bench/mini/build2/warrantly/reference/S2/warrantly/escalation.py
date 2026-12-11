"""F9: tickets that wait too long."""
from datetime import date
from typing import Any

from warrantly.dates import parse_day
from warrantly.tickets import number

WAITING = ("open", "diagnosed")
LIMIT_DAYS = 7


def escalations(data: dict[str, Any], day: date) -> list[str]:
    rows = []
    for ticket in data["tickets"]:
        if ticket["status"] not in WAITING:
            continue
        waited = (day - parse_day(ticket["opened"])).days
        if waited > LIMIT_DAYS:
            rows.append((waited, ticket["id"]))
    rows.sort(key=lambda row: (-row[0], number(row[1])))
    return [f"{tid} | {days} days" for days, tid in rows] or ["no escalations"]
