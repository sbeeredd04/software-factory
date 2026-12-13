"""Tenants: who rents, how to reach them, and their gate code.

Each tenant gets a six-digit gate code when added. Codes are handed out in order, starting at
100001, and are never reused.
"""
from __future__ import annotations

from lockbay.core import ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db import leases_repo, tenants_repo
from lockbay.services import audit

FIRST_GATE_CODE = 100001


def get(conn, tenant_id: str):
    row = tenants_repo.get(conn, ids.tenant_id(tenant_id))
    if row is None:
        raise NotFound(f"no tenant {tenant_id}")
    return row


def add(conn, tenant_id: str, name: str, email: str, phone: str | None, day: str) -> list[str]:
    tenant_id = ids.tenant_id(tenant_id)
    name = ids.name(name)
    email = ids.email(email)
    phone = ids.phone(phone)
    if tenants_repo.get(conn, tenant_id) is not None:
        raise Refused(f"tenant {tenant_id} already exists")
    code = issue_gate_code(conn)
    tenants_repo.insert(conn, tenant_id, name, email, phone, code, day)
    audit.record(conn, day, "add-tenant", f"{tenant_id} {name}")
    return [f"tenant {tenant_id} added with gate code {code}"]


def issue_gate_code(conn) -> str:
    """The next unused six-digit code."""
    value = tenants_repo.next_counter(conn, "gate_code", FIRST_GATE_CODE - 1)
    return f"{value:06d}"


def update_contact(conn, tenant_id: str, email: str | None, phone: str | None, day: str) -> list[str]:
    tenant = get(conn, tenant_id)
    new_email = ids.email(email) if email is not None else None
    new_phone = ids.phone(phone) if phone is not None else None
    if new_email is None and new_phone is None:
        return [f"tenant {tenant['id']} unchanged"]
    tenants_repo.update_contact(conn, tenant["id"], new_email, new_phone)
    audit.record(conn, day, "contact", tenant["id"])
    return [f"tenant {tenant['id']} updated"]


def active_lease_count(conn, tenant_id: str) -> int:
    return len(leases_repo.open_for_tenant(conn, tenant_id))


def listing(conn) -> list[str]:
    rows = tenants_repo.listing(conn)
    if not rows:
        return ["no tenants"]
    out = []
    for row in rows:
        count = active_lease_count(conn, row["id"])
        out.append(f"{row['id']} | {row['name']} | {row['email']} | {count} active")
    return out


def find(conn, text: str) -> list[str]:
    """Tenants whose id, name, email or phone contains TEXT, ignoring case."""
    needle = (text or "").strip().lower()
    if len(needle) < 2:
        raise BadInput("search text must be at least 2 characters")
    lines = []
    for row in tenants_repo.listing(conn):
        fields = [row["id"], row["name"], row["email"], row["phone"] or ""]
        if any(needle in field.lower() for field in fields):
            lines.append(f"{row['id']} | {row['name']} | {row['email']} | {row['phone'] or '-'}")
    return lines or ["no matches"]


def show(conn, tenant_id: str) -> list[str]:
    tenant = get(conn, tenant_id)
    lines = [f"{tenant['id']} | {tenant['name']} | {tenant['email']} | {tenant['phone'] or '-'}",
             f"gate code {tenant['gate_code']}"]
    from lockbay.services import autopay, gate_codes

    lines += gate_codes.extra_lines(conn, tenant["id"])
    lines += autopay.card_line(conn, tenant["id"])
    for lease in leases_repo.for_tenant(conn, tenant["id"]):
        if lease["end_on"]:
            lines.append(f"lease {lease['id']} | {lease['unit_id']} | {lease['start_on']} to {lease['end_on']}")
        else:
            lines.append(f"lease {lease['id']} | {lease['unit_id']} | since {lease['start_on']}")
    from lockbay.services import military

    if military.registered(conn, tenant["id"]):
        lines.append("military discount")
    return lines
