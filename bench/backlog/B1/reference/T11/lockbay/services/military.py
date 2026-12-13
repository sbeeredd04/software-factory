"""Military discount for active duty service members.

`military TENANT` registers a tenant, `military-off TENANT` removes the registration. Every
move-in invoice and every monthly invoice created for a registered tenant carries a
"military discount" of 10% of its rent line (see invoices.py for how discounts work).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.db.connection import one
from lockbay.services import audit, tenants

DISCOUNT_PERCENT = 10
LABEL = "military discount"


def registered(conn, tenant_id: str) -> bool:
    return one(conn, "SELECT tenant_id FROM military WHERE tenant_id = ?", (tenant_id,)) is not None


def discount_for(conn, tenant_id: str, rent_cents: int) -> dict[str, int]:
    if not registered(conn, tenant_id):
        return {}
    return {LABEL: rent_cents * DISCOUNT_PERCENT // 100}


def register(conn, tenant_id: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    day = dates.parse_day(day).isoformat()
    if registered(conn, tenant["id"]):
        raise Refused(f"{tenant['id']} already has the military discount")
    conn.execute("INSERT INTO military (tenant_id, since) VALUES (?, ?)", (tenant["id"], day))
    audit.record(conn, day, "military", tenant["id"])
    return [f"military discount on for {tenant['id']}"]


def remove(conn, tenant_id: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    day = dates.parse_day(day).isoformat()
    if not registered(conn, tenant["id"]):
        raise Refused(f"{tenant['id']} does not have the military discount")
    conn.execute("DELETE FROM military WHERE tenant_id = ?", (tenant["id"],))
    audit.record(conn, day, "military-off", tenant["id"])
    return [f"military discount off for {tenant['id']}"]
