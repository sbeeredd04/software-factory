"""One page about a tenant: contact details, open leases, balance, standing on DAY, alternate
contacts and how many notes and letters they have."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import leases_repo, notes_repo, ops_repo
from lockbay.services import accounts, contacts, delinquency, tenants


def report(conn, tenant_id: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    day = dates.parse_day(day_text)
    lines = [f"{tenant['id']} | {tenant['name']}",
             f"email | {tenant['email']}",
             f"phone | {tenant['phone'] or '-'}"]
    open_leases = leases_repo.open_for_tenant(conn, tenant["id"])
    for lease in open_leases:
        lines.append(f"lease {lease['id']} | {lease['unit_id']} | since {lease['start_on']}")
    if not open_leases:
        lines.append("no open lease")
    lines.append(f"balance | {fmt(accounts.balance_cents(conn, tenant['id']))}")
    lines.append(f"standing | {delinquency.standing(conn, tenant['id'], day)}")
    for row in contacts.contacts_of(conn, tenant["id"]):
        lines.append(f"alt | {row['name']} | {row['phone']} | {row['relation']}")
    lines.append(f"notes | {len(notes_repo.notes_for(conn, tenant['id']))}")
    lines.append(f"letters | {len(ops_repo.letters_for(conn, tenant['id']))}")
    return lines
