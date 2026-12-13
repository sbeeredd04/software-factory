"""The collections call list on a day.

Every tenant with an invoice past due on DAY, most days late first (then by tenant id):
tenant, name, phone, days late of the oldest overdue invoice, overdue amount, standing.
Alternate contacts follow their tenant on lines starting with "  alt".
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import tenants_repo
from lockbay.services import contacts, delinquency


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    found = []
    for tenant in tenants_repo.listing(conn):
        days, amount = delinquency.overdue(conn, tenant["id"], day)
        if amount > 0 and days > 0:
            found.append((days, amount, tenant))
    if not found:
        return ["nobody to call"]
    found.sort(key=lambda item: (-item[0], item[2]["id"]))
    lines = []
    for days, amount, tenant in found:
        lines.append(f"{tenant['id']} | {tenant['name']} | {tenant['phone'] or '-'} | {days} | {fmt(amount)} | "
                     f"{delinquency.standing_for(days)}")
        for row in contacts.contacts_of(conn, tenant["id"]):
            lines.append(f"  alt | {row['name']} | {row['phone']} | {row['relation']}")
    return lines
