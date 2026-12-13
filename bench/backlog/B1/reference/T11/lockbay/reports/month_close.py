"""Month-end close.

For a month: what was billed (totals of invoices issued in the month), collected (payments
received in the month, any method), refunded, written off and deposited in the month, and the
credit tenants hold at the end of it (unused payments of those days, minus refunds).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows, scalar
from lockbay.services import invoices


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon).isoformat()
    last = dates.last_of_month(dates.first_of(year, mon)).isoformat()
    span = (first, last)
    billed = sum(invoices.total(conn, row) for row in
                 all_rows(conn, "SELECT * FROM invoices WHERE issued_on BETWEEN ? AND ?", span))
    collected = scalar(conn, "SELECT SUM(amount_cents) FROM payments WHERE received_on BETWEEN ? AND ?", span, 0)
    refunded = scalar(conn, "SELECT SUM(amount_cents) FROM refunds WHERE day BETWEEN ? AND ?", span, 0)
    written = scalar(conn, "SELECT SUM(amount_cents) FROM write_offs WHERE day BETWEEN ? AND ?", span, 0)
    deposited = scalar(conn, "SELECT SUM(cash_cents + check_cents) FROM deposits WHERE day BETWEEN ? AND ?",
                       span, 0)
    received = scalar(conn, "SELECT SUM(amount_cents) FROM payments WHERE received_on <= ?", (last,), 0)
    applied = scalar(conn, "SELECT SUM(amount_cents) FROM allocations WHERE applied_on <= ?", (last,), 0)
    paid_back = scalar(conn, "SELECT SUM(amount_cents) FROM refunds WHERE day <= ?", (last,), 0)
    return [
        f"billed | {fmt(billed)}",
        f"collected | {fmt(collected)}",
        f"refunded | {fmt(refunded)}",
        f"written off | {fmt(written)}",
        f"deposited | {fmt(deposited)}",
        f"credit held | {fmt(received - applied - paid_back)}",
    ]
