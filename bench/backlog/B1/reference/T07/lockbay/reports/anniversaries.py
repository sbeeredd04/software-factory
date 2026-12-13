"""Lease anniversaries: the leases still open on the last day of a month that started in the same
calendar month of an earlier year. These are the leases a manager reviews for a rate increase.
One line per lease, by unit: lease id, unit, tenant, whole years held, current rate."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import leases_repo
from lockbay.services import rates


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    last = dates.last_of_month(dates.first_of(year, mon))
    lines = []
    for lease in sorted(leases_repo.active_on(conn, last.isoformat()), key=lambda row: row["unit_id"]):
        start = dates.from_iso(lease["start_on"])
        if start.month != mon or start.year >= year:
            continue
        held = year - start.year
        rate = rates.rate_on(conn, lease, last.isoformat())
        lines.append(f"{lease['id']} | {lease['unit_id']} | {lease['tenant_id']} | {held} years | {fmt(rate)}")
    return lines or ["no anniversaries"]
