"""Aged receivables on a day: each tenant's open balances by days past due.

Buckets: current (not yet past due), 1-30, 31-60, 61-90 and 90+ days. Balances are what is
unpaid now. Tenants are listed by id; a total line follows.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import tenants_repo
from lockbay.services import invoices

BUCKETS = ("current", "1-30", "31-60", "61-90", "90+")


def bucket_for(days_late: int) -> int:
    if days_late <= 0:
        return 0
    if days_late <= 30:
        return 1
    if days_late <= 60:
        return 2
    if days_late <= 90:
        return 3
    return 4


def tenant_buckets(conn, tenant_id: str, day) -> list[int]:
    amounts = [0] * len(BUCKETS)
    for row in invoices.open_invoices(conn, tenant_id):
        late = dates.days_between(dates.from_iso(row["due_on"]), day)
        amounts[bucket_for(late)] += invoices.balance(conn, row)
    return amounts


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    lines = ["tenant | " + " | ".join(BUCKETS)]
    totals = [0] * len(BUCKETS)
    for tenant in tenants_repo.listing(conn):
        amounts = tenant_buckets(conn, tenant["id"], day)
        if not any(amounts):
            continue
        totals = [a + b for a, b in zip(totals, amounts)]
        lines.append(f"{tenant['id']} | " + " | ".join(fmt(a) for a in amounts))
    if len(lines) == 1:
        return ["nothing owed"]
    lines.append("total | " + " | ".join(fmt(a) for a in totals))
    return lines
