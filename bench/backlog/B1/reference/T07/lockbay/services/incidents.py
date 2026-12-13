"""Incidents at the facility: break-ins, leaks, pests and anything else worth a record.

An incident has a day, a kind (break-in, leak, pest, other), a text and optionally the unit it
concerns. It stays open until resolved. A break-in on a unit with an open lease also adds a
note to the tenant's record, so whoever talks to them next knows (see notes.py).
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db import leases_repo, notes_repo
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, units

KINDS = ("break-in", "leak", "pest", "other")


def report(conn, kind_text: str, text: str, unit_id: str | None, day_text: str) -> list[str]:
    kind = (kind_text or "").strip().lower()
    if kind not in KINDS:
        raise BadInput(f"kind must be one of {', '.join(KINDS)}")
    what = ids.name(text, "text", 200)
    day = dates.parse_day(day_text).isoformat()
    unit = units.get(conn, unit_id) if unit_id else None
    cur = conn.execute("INSERT INTO incidents (day, unit_id, kind, text) VALUES (?, ?, ?, ?)",
                       (day, unit["id"] if unit else None, kind, what))
    lines = [f"incident {cur.lastrowid}: {kind}" + (f" at {unit['id']}" if unit else "")]
    if unit and kind == "break-in":
        lease = leases_repo.open_for_unit(conn, unit["id"])
        if lease is not None:
            notes_repo.note_insert(conn, lease["tenant_id"], day, f"break-in at {unit['id']}: {what}")
            lines.append(f"note added for {lease['tenant_id']}")
    audit.record(conn, day, "incident", f"{cur.lastrowid} {kind}")
    return lines


def resolve(conn, incident_id: int, day_text: str) -> list[str]:
    row = one(conn, "SELECT * FROM incidents WHERE id = ?", (incident_id,))
    if row is None:
        raise NotFound(f"no incident {incident_id}")
    if row["resolved_on"]:
        raise Refused(f"incident {incident_id} was resolved on {row['resolved_on']}")
    day = dates.parse_day(day_text).isoformat()
    if day < row["day"]:
        raise Refused(f"incident {incident_id} happened on {row['day']}")
    conn.execute("UPDATE incidents SET resolved_on = ? WHERE id = ?", (day, incident_id))
    audit.record(conn, day, "incident-resolved", str(incident_id))
    return [f"incident {incident_id} resolved"]


def listing(conn, open_only: bool) -> list[str]:
    sql = "SELECT * FROM incidents"
    if open_only:
        sql += " WHERE resolved_on IS NULL"
    rows = all_rows(conn, sql + " ORDER BY day, id")
    if not rows:
        return ["no incidents"]
    return [f"{row['id']} | {row['day']} | {row['kind']} | {row['unit_id'] or '-'} | "
            f"{'resolved ' + row['resolved_on'] if row['resolved_on'] else 'open'} | {row['text']}" for row in rows]
