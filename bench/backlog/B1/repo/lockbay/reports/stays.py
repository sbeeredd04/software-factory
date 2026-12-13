"""Length of stay: for ended leases, the number of days from start to end (both counted);
for open leases on a day, the days so far. Reports counts and whole-day averages (rounded
down)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db import leases_repo


def stay_days(start: str, end) -> int:
    return dates.days_between(dates.from_iso(start), end) + 1


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    ended, current = [], []
    for lease in leases_repo.listing(conn):
        if lease["start_on"] > day.isoformat():
            continue
        if lease["end_on"] and lease["end_on"] <= day.isoformat():
            ended.append(stay_days(lease["start_on"], dates.from_iso(lease["end_on"])))
        else:
            current.append(stay_days(lease["start_on"], day))
    lines = []
    for label, values in (("ended", ended), ("open", current)):
        avg = sum(values) // len(values) if values else 0
        lines.append(f"{label} | {len(values)} leases | avg {avg} days")
    return lines
