"""Identity checks at the desk.

A tenant shows a photo id once: `id-check TENANT --kind KIND --last4 DIGITS`, where KIND is
license, passport or state-id and DIGITS the last four characters of the document number
(letters and digits). Only those four are kept. Checking again replaces the record.
`unchecked` lists tenants with an open lease and no id check.
"""
from __future__ import annotations

import re

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.db.connection import all_rows
from lockbay.services import audit, tenants

KINDS = ("license", "passport", "state-id")
LAST4 = re.compile(r"^[A-Z0-9]{4}$")


def check(conn, tenant_id: str, kind_text: str, last4_text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    kind = (kind_text or "").strip().lower()
    if kind not in KINDS:
        raise BadInput(f"kind must be one of {', '.join(KINDS)}")
    last4 = (last4_text or "").strip().upper()
    if not LAST4.match(last4):
        raise BadInput("last4 must be 4 letters or digits")
    day = dates.parse_day(day_text).isoformat()
    conn.execute("INSERT INTO id_checks (tenant_id, kind, last4, checked_on) VALUES (?, ?, ?, ?)"
                 " ON CONFLICT(tenant_id) DO UPDATE SET kind = excluded.kind, last4 = excluded.last4,"
                 " checked_on = excluded.checked_on", (tenant["id"], kind, last4, day))
    audit.record(conn, day, "id-check", f"{tenant['id']} {kind}")
    return [f"{tenant['id']}: {kind} ending {last4} checked"]


def unchecked(conn) -> list[str]:
    rows = all_rows(conn, "SELECT DISTINCT l.tenant_id FROM leases l WHERE l.end_on IS NULL"
                          " AND l.tenant_id NOT IN (SELECT tenant_id FROM id_checks) ORDER BY l.tenant_id")
    return [row["tenant_id"] for row in rows] or ["everyone checked"]
