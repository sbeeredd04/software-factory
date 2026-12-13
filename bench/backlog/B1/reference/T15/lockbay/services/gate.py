"""The gate keypad. A check with a code on a day answers, in this order of precedence:

    (vendor codes)              see vendors.py
    denied: unknown code        no tenant has the code
    denied: revoked code        the code was revoked (see gate_codes.py)
    denied: no active lease     the tenant has no lease active on that day
    denied: overlocked          the tenant is overlocked or worse (see delinquency.py)
    open: TENANT                otherwise

Every check is written to the gate log, whatever the answer.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.db import gatelog_repo, leases_repo, tenants_repo
from lockbay.services import delinquency, vendors


def has_active_lease(conn, tenant_id: str, day: str) -> bool:
    return any(lease["tenant_id"] == tenant_id for lease in leases_repo.active_on(conn, day))


def decide(conn, code: str, day) -> tuple[str | None, str]:
    vendor = vendors.decide(conn, code, day)
    if vendor is not None:
        return None, vendor
    row = tenants_repo.gate_code_row(conn, code)
    if row is None:
        return None, "denied: unknown code"
    tenant = tenants_repo.get(conn, row["tenant_id"])
    if row["revoked_on"] is not None:
        return tenant["id"], "denied: revoked code"
    if not has_active_lease(conn, tenant["id"], day.isoformat()):
        return tenant["id"], "denied: no active lease"
    if delinquency.locked_out(conn, tenant["id"], day):
        return tenant["id"], "denied: overlocked"
    return tenant["id"], f"open: {tenant['id']}"


def check(conn, code_text: str, day_text: str) -> list[str]:
    code = ids.gate_code(code_text)
    day = dates.parse_day(day_text)
    tenant_id, result = decide(conn, code, day)
    gatelog_repo.gate_log_insert(conn, day.isoformat(), code, tenant_id, result)
    return [result]


def log(conn, day_text: str | None) -> list[str]:
    day = dates.parse_day(day_text).isoformat() if day_text else None
    rows = gatelog_repo.gate_log(conn, day)
    if not rows:
        return ["no gate checks"]
    return [f"{row['day']} | {row['code']} | {row['result']}" for row in rows]
