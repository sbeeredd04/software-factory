"""F4, F5 and F7: repair tickets and their status flow."""
from datetime import date
from typing import Any

from warrantly.charges import cancel_charge, closing_charge
from warrantly.dates import parse_day
from warrantly.errors import WarrantlyError
from warrantly.money import fmt
from warrantly.units import check_after_sale, coverage_end, find_unit, original_end

STATUSES = ("open", "diagnosed", "repaired", "closed", "cancelled")
NEXT = {"open": "diagnosed", "diagnosed": "repaired", "repaired": "closed"}
DONE = ("closed", "cancelled")
CANCELLABLE = ("open", "diagnosed")
LABELS = {"in": "in warranty", "ext": "in extension", "out": "out of warranty"}


def number(ticket_id: str) -> int:
    return int(ticket_id[1:])


def find_ticket(data: dict[str, Any], ticket_id: str) -> dict[str, Any]:
    for ticket in data["tickets"]:
        if ticket["id"] == ticket_id:
            return ticket
    raise WarrantlyError(f"unknown ticket {ticket_id}")


REPEAT_DAYS = 30


def is_repeat(data: dict[str, Any], serial: str, day: date) -> bool:
    """F16: opened within 30 days after another ticket on the unit was closed."""
    for ticket in data["tickets"]:
        if ticket["serial"] == serial and ticket["status"] == "closed":
            if 0 <= (day - parse_day(ticket["changed"])).days <= REPEAT_DAYS:
                return True
    return False


def open_ticket(data: dict[str, Any], serial: str, day: date) -> str:
    unit = find_unit(data, serial)
    check_after_sale(unit, day)
    if any(t["serial"] == serial and t["status"] not in DONE for t in data["tickets"]):
        raise WarrantlyError(f"{serial} already has an active ticket", 3)
    ticket_id = f"T{data['next_ticket']}"
    data["next_ticket"] += 1
    if day <= original_end(data, unit):
        warranty = "in"
    elif day <= coverage_end(data, unit):
        warranty = "ext"
    else:
        warranty = "out"
    repeat = is_repeat(data, serial, day)
    data["tickets"].append({
        "id": ticket_id, "serial": serial, "opened": day.isoformat(), "status": "open",
        "changed": day.isoformat(), "warranty": warranty, "uses": [], "repeat": repeat,
    })
    return f"{ticket_id} opened, {LABELS[warranty]}" + (", repeat" if repeat else "")


def move(data: dict[str, Any], ticket_id: str, status: str, day: date) -> str:
    ticket = find_ticket(data, ticket_id)
    if status not in STATUSES:
        raise WarrantlyError(f"unknown status {status}")
    allowed = ticket["status"] in CANCELLABLE if status == "cancelled" else NEXT.get(ticket["status"]) == status
    if not allowed:
        raise WarrantlyError(f"{ticket_id} cannot move from {ticket['status']} to {status}", 4)
    if day < parse_day(ticket["changed"]):
        raise WarrantlyError(f"{ticket_id} last changed on {ticket['changed']}")
    previous = ticket["status"]
    ticket["status"] = status
    ticket["changed"] = day.isoformat()
    if status not in DONE:
        return f"{ticket_id} {status}"
    charge = closing_charge(data, ticket) if status == "closed" else cancel_charge(data, ticket, previous)
    ticket["charge"] = fmt(charge)
    return f"{ticket_id} {status}, charge {fmt(charge)}"


def list_tickets(data: dict[str, Any], status: str | None) -> list[str]:
    if status is not None and status not in STATUSES:
        raise WarrantlyError(f"unknown status {status}")
    rows = [t for t in data["tickets"] if status is None or t["status"] == status]
    rows.sort(key=lambda t: (t["opened"], number(t["id"])))
    lines = [f"{t['id']} | {t['serial']} | {t['status']} | {t['opened']}" for t in rows]
    return lines or ["no tickets"]
