"""Email reminders.

`reminders --on DAY` queues one email per invoice with a balance that falls due within the next
3 days (due day from DAY to DAY plus 3), to the tenant's email, with the subject
"Invoice N is due on YYYY-MM-DD". An invoice is reminded once. Sending is done by the mail
relay, which reads the outbox.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db import invoices_repo, outbox_repo, tenants_repo
from lockbay.services import audit, invoices

LEAD_DAYS = 3


def queue_due(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    last = dates.add_days(day, LEAD_DAYS).isoformat()
    lines = []
    for row in invoices_repo.all_invoices(conn):
        if not day.isoformat() <= row["due_on"] <= last:
            continue
        if invoices.balance(conn, row) <= 0:
            continue
        ref = f"reminder:{row['id']}"
        if outbox_repo.queued(conn, ref):
            continue
        tenant = tenants_repo.get(conn, row["tenant_id"])
        subject = f"Invoice {row['id']} is due on {row['due_on']}"
        outbox_repo.queue(conn, day.isoformat(), tenant["id"], tenant["email"], subject, ref)
        lines.append(f"{tenant['email']} | {subject}")
    if lines:
        audit.record(conn, day.isoformat(), "reminders", f"{len(lines)} queued")
    return lines or ["no reminders"]


def outbox(conn, day_text: str | None) -> list[str]:
    day = dates.parse_day(day_text).isoformat() if day_text else None
    rows = outbox_repo.outbox(conn, day)
    if not rows:
        return ["outbox empty"]
    return [f"{row['day']} | {row['email']} | {row['subject']}" for row in rows]
