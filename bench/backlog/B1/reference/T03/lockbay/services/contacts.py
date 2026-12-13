"""Alternate contacts of a tenant (someone to call when the tenant cannot be reached).

A tenant has at most 2 alternate contacts. A contact has a name, a phone number and a relation
(for example "spouse"). Lien notices are also read to the alternate contacts by phone, so
collections lists them next to the tenant.
"""
from __future__ import annotations

from lockbay.core import ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, tenants

MAX_CONTACTS = 2


def contacts_of(conn, tenant_id: str):
    return all_rows(conn, "SELECT * FROM contacts WHERE tenant_id = ? ORDER BY id", (tenant_id,))


def add(conn, tenant_id: str, name: str, phone: str, relation: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    clean_name = ids.name(name)
    clean_phone = ids.phone(phone)
    if clean_phone is None:
        raise BadInput("a contact needs a phone number")
    clean_relation = ids.name(relation, "relation", 20).lower()
    if len(contacts_of(conn, tenant["id"])) >= MAX_CONTACTS:
        raise Refused(f"{tenant['id']} already has {MAX_CONTACTS} contacts")
    cur = conn.execute("INSERT INTO contacts (tenant_id, name, phone, relation) VALUES (?, ?, ?, ?)",
                       (tenant["id"], clean_name, clean_phone, clean_relation))
    audit.record(conn, day, "contact", f"{tenant['id']} {clean_name}")
    return [f"contact {cur.lastrowid}: {clean_name} ({clean_relation}) for {tenant['id']}"]


def remove(conn, contact_id: int, day: str) -> list[str]:
    row = one(conn, "SELECT * FROM contacts WHERE id = ?", (contact_id,))
    if row is None:
        raise NotFound(f"no contact {contact_id}")
    conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    audit.record(conn, day, "contact-removed", f"{row['tenant_id']} {row['name']}")
    return [f"contact {contact_id} removed"]


def listing(conn, tenant_id: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    rows = contacts_of(conn, tenant["id"])
    if not rows:
        return ["no contacts"]
    return [f"{row['id']} | {row['name']} | {row['phone']} | {row['relation']}" for row in rows]
