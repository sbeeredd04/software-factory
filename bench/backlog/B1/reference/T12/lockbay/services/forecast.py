"""Next-month forecast: what billing the given month would charge if nothing else changed.

For each lease that the monthly run would bill for that month (see billing.py) and that has no
invoice for it yet, the rate in effect on the 1st plus its plan price. Leases already billed
count with their invoice's total instead. Grouped by size class, plus a total.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, leases_repo, units_repo
from lockbay.services import billing, invoices, sizes


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon).isoformat()
    period = f"{year:04d}-{mon:02d}"
    by_size: dict[str, int] = {}
    count = 0
    for lease in leases_repo.billable_for(conn, first):
        existing = invoices_repo.for_lease_period(conn, lease["id"], period)
        if existing is not None:
            amount = invoices.total(conn, existing)
        else:
            amount = billing.amounts_total(billing.monthly_amounts(conn, lease, first))
        size = units_repo.get(conn, lease["unit_id"])["size"]
        by_size[size] = by_size.get(size, 0) + amount
        count += 1
    if not count:
        return ["nothing to bill"]
    lines = [f"{size} | {fmt(by_size[size])}" for size in sorted(by_size, key=sizes.order)]
    lines.append(f"total | {fmt(sum(by_size.values()))} | {count} leases")
    return lines
