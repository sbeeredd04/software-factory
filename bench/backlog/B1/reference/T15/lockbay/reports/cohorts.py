"""Move-in cohorts of a year: for each month with move-ins, how many leases started that month,
how many of them are still open on the reference day, and that share as a whole percent
(rounded down)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db.connection import all_rows


def report(conn, year_text: str, day_text: str) -> list[str]:
    try:
        year = int(year_text)
    except ValueError:
        from lockbay.core.errors import BadInput

        raise BadInput(f"year must be a number: {year_text!r}") from None
    day = dates.parse_day(day_text).isoformat()
    rows = all_rows(conn, "SELECT start_on, end_on FROM leases WHERE start_on LIKE ?", (f"{year:04d}-%",))
    months: dict[str, list[int]] = {}
    for row in rows:
        pair = months.setdefault(row["start_on"][:7], [0, 0])
        pair[0] += 1
        if row["end_on"] is None or row["end_on"] >= day:
            pair[1] += 1
    if not months:
        return ["no move-ins"]
    lines = []
    for month, (started, still) in sorted(months.items()):
        lines.append(f"{month} | {started} moved in | {still} still here | {still * 100 // started}%")
    return lines
