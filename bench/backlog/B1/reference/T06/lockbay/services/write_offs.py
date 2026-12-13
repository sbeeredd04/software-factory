"""Writing off bad debt.

`write-off INVOICE --reason TEXT --on DAY` gives up on what is left to pay on an invoice: the
whole balance on DAY is written off at once, and the invoice is then settled (balance 0). It is
allowed only when the invoice is more than 90 days past due on DAY or its lease has ended, and
only while the invoice has a balance. A written-off invoice is no longer overdue, so it no
longer counts for late fees, delinquency or letters. Payments received later for it are not
applied to it; they become credit.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import Refused
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows
from lockbay.services import audit, invoices, leases

MIN_DAYS_PAST_DUE = 90


def write_off(conn, invoice_id: int, reason: str, day_text: str) -> list[str]:
    row = invoices.get(conn, invoice_id)
    why = ids.name(reason, "reason")
    day = dates.parse_day(day_text)
    owed = invoices.balance(conn, row)
    if owed <= 0:
        raise Refused(f"invoice {invoice_id} has nothing to write off")
    lease = leases.get(conn, row["lease_id"])
    late = dates.days_between(dates.from_iso(row["due_on"]), day)
    ended = lease["end_on"] is not None and lease["end_on"] <= day.isoformat()
    if late <= MIN_DAYS_PAST_DUE and not ended:
        raise Refused(f"invoice {invoice_id} is only {max(late, 0)} days past due")
    conn.execute("INSERT INTO write_offs (invoice_id, day, amount_cents, reason) VALUES (?, ?, ?, ?)",
                 (invoice_id, day.isoformat(), owed, why))
    audit.record(conn, day.isoformat(), "write-off", f"invoice {invoice_id} {fmt(owed)}")
    return [f"invoice {invoice_id}: {fmt(owed)} written off"]


def listing(conn, month: str | None) -> list[str]:
    rows = all_rows(conn, "SELECT w.*, i.tenant_id FROM write_offs w JOIN invoices i ON i.id = w.invoice_id"
                          " ORDER BY w.day, w.id")
    if month:
        year, mon = dates.parse_month(month)
        key = f"{year:04d}-{mon:02d}"
        rows = [row for row in rows if row["day"].startswith(key)]
    if not rows:
        return ["no write-offs"]
    lines = [f"{row['day']} | invoice {row['invoice_id']} | {row['tenant_id']} | {fmt(row['amount_cents'])} | "
             f"{row['reason']}" for row in rows]
    lines.append(f"total | {fmt(sum(row['amount_cents'] for row in rows))}")
    return lines
