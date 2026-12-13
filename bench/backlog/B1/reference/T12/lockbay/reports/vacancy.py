"""Vacant units on a day and how long they have been empty: days since the end of their last
lease, or since the unit was added when it never had one. Longest empty first, then unit id."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db import units_repo
from lockbay.db.connection import scalar


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    rows = []
    for unit in units_repo.listing(conn, status="available"):
        last_end = scalar(conn, "SELECT MAX(end_on) FROM leases WHERE unit_id = ?", (unit["id"],))
        since = last_end or unit["created_on"]
        days = max(0, dates.days_between(dates.from_iso(since), day))
        rows.append((-days, unit["id"], unit["size"]))
    if not rows:
        return ["no vacant units"]
    return [f"{unit_id} | {size} | {-neg} days" for neg, unit_id, size in sorted(rows)]
