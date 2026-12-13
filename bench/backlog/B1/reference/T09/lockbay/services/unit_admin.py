"""Renaming units and changing street rates of a whole size class.

`rename-unit OLD NEW` gives a unit a new id. Only a unit that has never been leased can be
renamed (leases, invoices and history keep the id they were written with); its features move
with it. `set-rates --size CLASS --rate AMOUNT` sets the street rate of every unit of that size
class (open leases keep their own rate).
"""
from __future__ import annotations

from lockbay.core import ids
from lockbay.core.errors import Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import units_repo
from lockbay.db.connection import one
from lockbay.services import audit, sizes, units


def rename(conn, old_id: str, new_id: str, day: str) -> list[str]:
    unit = units.get(conn, old_id)
    target = ids.unit_id(new_id)
    if units_repo.get(conn, target) is not None:
        raise Refused(f"unit {target} already exists")
    if one(conn, "SELECT 1 FROM leases WHERE unit_id = ?", (unit["id"],)) is not None:
        raise Refused(f"unit {unit['id']} has been leased")
    conn.execute("PRAGMA defer_foreign_keys = ON")
    conn.execute("UPDATE units SET id = ? WHERE id = ?", (target, unit["id"]))
    for table in ("unit_features", "work_orders", "locks"):
        conn.execute(f"UPDATE {table} SET unit_id = ? WHERE unit_id = ?", (target, unit["id"]))
    audit.record(conn, day, "rename-unit", f"{unit['id']} -> {target}")
    return [f"unit {unit['id']} is now {target}"]


def set_rates(conn, size_text: str, rate_text: str, day: str) -> list[str]:
    size = sizes.parse_class(size_text)
    rate = parse_amount(rate_text)
    rows = units_repo.listing(conn, size=size)
    for row in rows:
        units_repo.set_rate(conn, row["id"], rate)
    audit.record(conn, day, "set-rates", f"{size} {fmt(rate)} {len(rows)} units")
    noun = "unit" if len(rows) == 1 else "units"
    return [f"{len(rows)} {size} {noun} now {fmt(rate)}"]
