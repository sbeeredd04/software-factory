"""Billing of a month by unit size class: invoices issued in the month and their totals, per size
class in size order (S, M, L, XL), then all together."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows
from lockbay.services import invoices, sizes


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    rows = all_rows(conn, "SELECT i.*, u.size AS unit_size FROM invoices i JOIN leases l ON l.id = i.lease_id"
                          " JOIN units u ON u.id = l.unit_id WHERE i.issued_on BETWEEN ? AND ?",
                    (first.isoformat(), dates.last_of_month(first).isoformat()))
    if not rows:
        return ["nothing billed"]
    lines = []
    for size in sizes.CLASSES:
        group = [row for row in rows if row["unit_size"] == size]
        if group:
            lines.append(f"{size} | {len(group)} | {fmt(sum(invoices.total(conn, row) for row in group))}")
    lines.append(f"all | {len(rows)} | {fmt(sum(invoices.total(conn, row) for row in rows))}")
    return lines
