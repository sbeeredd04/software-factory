"""Spare unit keys lent out (to a locksmith, a mover, a family member with the tenant's consent).

A unit's spare key is either in the office or lent to one borrower; it must come back before it
is lent again. `keys-out` lists keys not yet back, oldest first, with how many days they have
been out on DAY.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import NotFound, Refused
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, units


def lend(conn, unit_id: str, borrower: str, day_text: str) -> list[str]:
    unit = units.get(conn, unit_id)
    who = ids.name(borrower, "borrower")
    day = dates.parse_day(day_text).isoformat()
    loan = one(conn, "SELECT * FROM key_loans WHERE unit_id = ? AND back_on IS NULL", (unit["id"],))
    if loan is not None:
        raise Refused(f"the key of {unit['id']} is out with {loan['borrower']} since {loan['out_on']}")
    cur = conn.execute("INSERT INTO key_loans (unit_id, borrower, out_on) VALUES (?, ?, ?)", (unit["id"], who, day))
    audit.record(conn, day, "key-out", f"{unit['id']} {who}")
    return [f"key loan {cur.lastrowid}: {unit['id']} to {who}"]


def give_back(conn, unit_id: str, day_text: str) -> list[str]:
    unit = units.get(conn, unit_id)
    day = dates.parse_day(day_text).isoformat()
    loan = one(conn, "SELECT * FROM key_loans WHERE unit_id = ? AND back_on IS NULL", (unit["id"],))
    if loan is None:
        raise NotFound(f"the key of {unit['id']} is not out")
    if day < loan["out_on"]:
        raise Refused(f"the key went out on {loan['out_on']}")
    conn.execute("UPDATE key_loans SET back_on = ? WHERE id = ?", (day, loan["id"]))
    audit.record(conn, day, "key-back", unit["id"])
    return [f"key of {unit['id']} back after {dates.days_between(dates.from_iso(loan['out_on']), dates.from_iso(day))} days"]


def outstanding(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    rows = all_rows(conn, "SELECT * FROM key_loans WHERE back_on IS NULL ORDER BY out_on, id")
    if not rows:
        return ["all keys in"]
    return [f"{row['unit_id']} | {row['borrower']} | since {row['out_on']} | "
            f"{dates.days_between(dates.from_iso(row['out_on']), day)} days" for row in rows]
