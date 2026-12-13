"""Retention by move-in month.

For every month with move-ins up to DAY: how many leases started that month, and how many of
them were still open 3, 6 and 12 months after their start ("-" when that point is after DAY).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db.connection import all_rows

POINTS = (3, 6, 12)


def still_open(lease, months: int):
    point = dates.add_months(dates.from_iso(lease["start_on"]), months).isoformat()
    return lease["end_on"] is None or lease["end_on"] >= point


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    leases = all_rows(conn, "SELECT * FROM leases WHERE start_on <= ? ORDER BY start_on, id", (day.isoformat(),))
    if not leases:
        return ["no move-ins"]
    cohorts: dict[str, list] = {}
    for lease in leases:
        cohorts.setdefault(lease["start_on"][:7], []).append(lease)
    lines = ["month | moved in | " + " | ".join(f"{p} months" for p in POINTS)]
    for month, group in cohorts.items():
        cells = []
        for months in POINTS:
            reached = [l for l in group if dates.add_months(dates.from_iso(l["start_on"]), months) <= day]
            if len(reached) < len(group):
                cells.append("-")
            else:
                cells.append(str(sum(1 for l in group if still_open(l, months))))
        lines.append(f"{month} | {len(group)} | " + " | ".join(cells))
    return lines
