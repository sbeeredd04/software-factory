"""The history of one unit: every lease on it in order, with the days it ran (to its end, or to
DAY while open) and what its invoices billed in all. A summary line gives the days occupied and
the billed total."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows
from lockbay.services import invoices, units


def lease_days(lease, day) -> int:
    start = dates.from_iso(lease["start_on"])
    end = dates.from_iso(lease["end_on"]) if lease["end_on"] else day
    return max(dates.days_between(start, end) + 1, 0)


def report(conn, unit_id: str, day_text: str) -> list[str]:
    unit = units.get(conn, unit_id)
    day = dates.parse_day(day_text)
    leases = all_rows(conn, "SELECT * FROM leases WHERE unit_id = ? ORDER BY start_on, id", (unit["id"],))
    if not leases:
        return [f"unit {unit['id']} has never been leased"]
    lines, days_total, billed_total = [], 0, 0
    for lease in leases:
        days = lease_days(lease, day)
        billed = sum(invoices.total(conn, row) for row in
                     all_rows(conn, "SELECT * FROM invoices WHERE lease_id = ?", (lease["id"],)))
        days_total += days
        billed_total += billed
        lines.append(f"lease {lease['id']} | {lease['tenant_id']} | {lease['start_on']} | "
                     f"{lease['end_on'] or 'open'} | {days} days | {fmt(billed)}")
    lines.append(f"total | {days_total} days | {fmt(billed_total)}")
    return lines
