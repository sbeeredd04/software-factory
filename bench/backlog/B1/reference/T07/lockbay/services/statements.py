"""Monthly statement emails.

`send-statements --month YYYY-MM --on DAY` queues one email to every tenant who owes money on
DAY, with the subject "Statement for YYYY-MM: balance X". A tenant gets one statement per month
however often the command runs. Tenants with nothing owed get none.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import outbox_repo, tenants_repo
from lockbay.services import audit, invoices


def owed_on(conn, tenant_id: str, day: str) -> int:
    return sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant_id)
               if row["issued_on"] <= day)


def send(conn, month: str, day_text: str) -> list[str]:
    year, mon = dates.parse_month(month)
    key = f"{year:04d}-{mon:02d}"
    day = dates.parse_day(day_text).isoformat()
    lines = []
    for tenant in tenants_repo.listing(conn):
        owed = owed_on(conn, tenant["id"], day)
        ref = f"statement:{tenant['id']}:{key}"
        if owed <= 0 or outbox_repo.queued(conn, ref):
            continue
        subject = f"Statement for {key}: balance {fmt(owed)}"
        outbox_repo.queue(conn, day, tenant["id"], tenant["email"], subject, ref)
        lines.append(f"{tenant['email']} | {subject}")
    if lines:
        audit.record(conn, day, "statements", f"{key} {len(lines)} queued")
    return lines or ["no statements to send"]
