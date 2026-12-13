"""Holds: keeping an available unit for a tenant who has not signed yet.

A hold lasts HOLD_DAYS days, the day it is placed being the first. A tenant may have at most
MAX_PER_TENANT holds in force on a day. While it is in force only the
holder may start a lease on the unit. It ends early when the holder moves in or when it is
released; an ended hold is no longer in force from that day on. A held unit still shows as
available in the unit list.
"""
from __future__ import annotations

from datetime import timedelta

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, tenants, units

HOLD_DAYS = 3
MAX_PER_TENANT = 2

IN_FORCE = "start_on <= :day AND last_on >= :day AND (ended_on IS NULL OR ended_on > :day)"


def in_force(conn, unit_id: str, day: str):
    return one(conn, f"SELECT * FROM holds WHERE unit_id = :unit AND {IN_FORCE}", {"unit": unit_id, "day": day})


def place(conn, unit_id: str, tenant_id: str, day: str) -> list[str]:
    unit = units.get(conn, unit_id)
    tenant = tenants.get(conn, tenant_id)
    first = dates.parse_day(day)
    if unit["status"] != units.AVAILABLE:
        raise Refused(f"unit {unit['id']} is not available")
    held = in_force(conn, unit["id"], first.isoformat())
    if held is not None:
        raise Refused(f"unit {unit['id']} is held for {held['tenant_id']}")
    mine = all_rows(conn, f"SELECT id FROM holds WHERE tenant_id = :tenant AND {IN_FORCE}",
                    {"tenant": tenant["id"], "day": first.isoformat()})
    if len(mine) >= MAX_PER_TENANT:
        raise Refused(f"{tenant['id']} already holds {MAX_PER_TENANT} units")
    last = (first + timedelta(days=HOLD_DAYS - 1)).isoformat()
    conn.execute("INSERT INTO holds (unit_id, tenant_id, start_on, last_on) VALUES (?, ?, ?, ?)",
                 (unit["id"], tenant["id"], first.isoformat(), last))
    audit.record(conn, first.isoformat(), "hold", f"{unit['id']} {tenant['id']} until {last}")
    return [f"unit {unit['id']} held for {tenant['id']} until {last}"]


def check_move_in(conn, unit_id: str, tenant_id: str, day: str) -> None:
    """Refuse a lease start by anyone but the holder; the holder's move-in ends the hold."""
    held = in_force(conn, unit_id, day)
    if held is None:
        return
    if held["tenant_id"] != tenant_id:
        raise Refused(f"unit {unit_id} is held for {held['tenant_id']}")
    conn.execute("UPDATE holds SET ended_on = ? WHERE id = ?", (day, held["id"]))


def release(conn, unit_id: str, day: str) -> list[str]:
    unit = units.get(conn, unit_id)
    day = dates.parse_day(day).isoformat()
    held = in_force(conn, unit["id"], day)
    if held is None:
        raise Refused(f"unit {unit['id']} is not held")
    conn.execute("UPDATE holds SET ended_on = ? WHERE id = ?", (day, held["id"]))
    audit.record(conn, day, "release", unit["id"])
    return [f"hold on {unit['id']} released"]


def listing(conn, day: str) -> list[str]:
    day = dates.parse_day(day).isoformat()
    rows = all_rows(conn, f"SELECT * FROM holds WHERE {IN_FORCE} ORDER BY unit_id", {"day": day})
    if not rows:
        return ["no holds"]
    return [f"{row['unit_id']} | {row['tenant_id']} | until {row['last_on']}" for row in rows]
