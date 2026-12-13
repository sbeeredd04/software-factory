"""Gate codes of tenants. A tenant can have several, each with a label.

The code a tenant gets when added is labelled "primary". `gate-code TENANT --label LABEL` issues
another one from the same sequence (see tenants.issue_gate_code), so no code is handed out
twice; the labels of a tenant's live codes are all different. A revoked code stays on record:
the gate answers "denied: revoked code" for it and no vendor code may take it.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db import tenants_repo
from lockbay.services import audit, tenants


def issue(conn, tenant_id: str, label: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    label = (label or "").strip()
    if not label:
        raise BadInput("a gate code needs a label")
    day = dates.parse_day(day).isoformat()
    if any(row["label"] == label for row in tenants_repo.live_codes(conn, tenant["id"])):
        raise Refused(f"{tenant['id']} already has a live code labelled {label}")
    code = tenants.issue_gate_code(conn)
    tenants_repo.gate_code_insert(conn, code, tenant["id"], label, day)
    audit.record(conn, day, "gate-code", f"{tenant['id']} {label}")
    return [f"gate code {code} ({label}) for {tenant['id']}"]


def revoke(conn, code_text: str, day: str) -> list[str]:
    code = ids.gate_code(code_text)
    day = dates.parse_day(day).isoformat()
    row = tenants_repo.gate_code_row(conn, code)
    if row is None:
        raise NotFound(f"no gate code {code}")
    if row["revoked_on"] is not None:
        raise Refused(f"gate code {code} was revoked on {row['revoked_on']}")
    conn.execute("UPDATE gate_codes SET revoked_on = ? WHERE code = ?", (day, code))
    audit.record(conn, day, "revoke-code", f"{row['tenant_id']} {code}")
    return [f"gate code {code} revoked"]


def extra_lines(conn, tenant_id: str) -> list[str]:
    """The tenant's live codes other than the primary one, as shown by `tenant`."""
    return [f"gate code {row['code']} ({row['label']})" for row in tenants_repo.live_codes(conn, tenant_id)
            if row["label"] != "primary"]
