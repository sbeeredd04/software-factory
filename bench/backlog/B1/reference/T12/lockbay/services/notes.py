"""Free text notes on a tenant, shown oldest first."""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.db import notes_repo
from lockbay.services import audit, tenants


def add(conn, tenant_id: str, text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    body = ids.name(text, "note", limit=500)
    day = dates.parse_day(day_text).isoformat()
    note_id = notes_repo.note_insert(conn, tenant["id"], day, body)
    audit.record(conn, day, "note", f"{tenant['id']} #{note_id}")
    return [f"note {note_id} added"]


def listing(conn, tenant_id: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    rows = notes_repo.notes_for(conn, tenant["id"])
    if not rows:
        return ["no notes"]
    return [f"{row['day']} | {row['text']}" for row in rows]
