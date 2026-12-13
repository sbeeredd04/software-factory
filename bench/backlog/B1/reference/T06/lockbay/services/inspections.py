"""Move-out inspections.

After a lease has ended, its unit is inspected once: `inspect LEASE --result clean|damage`,
with an optional note. A unit found damaged gets an open work order "damage found at move-out"
so it is repaired before it is rented again (see work_orders.py).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.db import ops_repo
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, leases

RESULTS = ("clean", "damage")


def inspect(conn, lease_id: int, result_text: str, note: str | None, day_text: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    day = dates.parse_day(day_text).isoformat()
    result = (result_text or "").strip().lower()
    if result not in RESULTS:
        raise BadInput(f"result must be clean or damage: {result_text!r}")
    if lease["end_on"] is None:
        raise Refused(f"lease {lease_id} has not ended")
    if day < lease["end_on"]:
        raise Refused(f"lease {lease_id} ended on {lease['end_on']}")
    if one(conn, "SELECT 1 FROM inspections WHERE lease_id = ?", (lease_id,)) is not None:
        raise Refused(f"lease {lease_id} was already inspected")
    conn.execute("INSERT INTO inspections (lease_id, day, result, note) VALUES (?, ?, ?, ?)",
                 (lease_id, day, result, (note or "").strip()))
    lines = [f"lease {lease_id}: {result}"]
    if result == "damage":
        order_id = ops_repo.work_order_insert(conn, lease["unit_id"], day, "damage found at move-out")
        lines.append(f"work order {order_id} opened for {lease['unit_id']}")
    audit.record(conn, day, "inspection", f"lease {lease_id} {result}")
    return lines


def listing(conn, month: str | None) -> list[str]:
    rows = all_rows(conn, "SELECT i.*, l.unit_id FROM inspections i JOIN leases l ON l.id = i.lease_id"
                          " ORDER BY i.day, i.id")
    if month:
        year, mon = dates.parse_month(month)
        key = f"{year:04d}-{mon:02d}"
        rows = [row for row in rows if row["day"].startswith(key)]
    if not rows:
        return ["no inspections"]
    return [f"{row['day']} | lease {row['lease_id']} | {row['unit_id']} | {row['result']}"
            + (f" | {row['note']}" if row["note"] else "") for row in rows]


def uninspected(conn) -> list[str]:
    rows = all_rows(conn, "SELECT * FROM leases WHERE end_on IS NOT NULL"
                          " AND id NOT IN (SELECT lease_id FROM inspections) ORDER BY end_on, id")
    if not rows:
        return ["all move-outs inspected"]
    return [f"lease {row['id']} | {row['unit_id']} | ended {row['end_on']}" for row in rows]
