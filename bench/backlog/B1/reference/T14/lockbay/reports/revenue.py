"""Revenue for a month: what the invoices of that period charge, by kind of charge, and what
was received in payments during the calendar month (refunds subtracted)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, payments_repo
from lockbay.db.connection import scalar
from lockbay.services import invoices


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    period = f"{year:04d}-{mon:02d}"
    kinds: dict[str, int] = {}
    billed = 0
    for row in invoices_repo.for_period(conn, period):
        for label, cents in invoices.lines_of(conn, row):
            kinds[label] = kinds.get(label, 0) + cents
        billed += invoices.total(conn, row)
    first = dates.first_of(year, mon)
    last = dates.last_of_month(first)
    received = sum(row["amount_cents"] for row in payments_repo.received_between(conn, first.isoformat(), last.isoformat()))
    refunded = scalar(conn, "SELECT SUM(amount_cents) FROM refunds WHERE day BETWEEN ? AND ?",
                      (first.isoformat(), last.isoformat()), 0)
    lines = [f"{label} | {fmt(cents)}" for label, cents in kinds.items()]
    lines.append(f"billed | {fmt(billed)}")
    lines.append(f"collected | {fmt(received - refunded)}")
    return lines
