"""Unit turnover of a year: for each unit, the leases that ended in the year and the leases that
started in it. Units with no lease ending or starting that year are left out. Most move-outs
first, then unit id."""
from __future__ import annotations

from lockbay.db.connection import all_rows


def report(conn, year_text: str) -> list[str]:
    if not year_text.isdigit():
        from lockbay.core.errors import BadInput

        raise BadInput(f"year must be a number: {year_text!r}")
    prefix = f"{int(year_text):04d}-%"
    ended = {row["unit_id"]: row["n"] for row in all_rows(
        conn, "SELECT unit_id, COUNT(*) AS n FROM leases WHERE end_on LIKE ? GROUP BY unit_id", (prefix,))}
    started = {row["unit_id"]: row["n"] for row in all_rows(
        conn, "SELECT unit_id, COUNT(*) AS n FROM leases WHERE start_on LIKE ? GROUP BY unit_id", (prefix,))}
    units = sorted(set(ended) | set(started), key=lambda u: (-ended.get(u, 0), u))
    if not units:
        return ["no turnover"]
    return [f"{u} | {ended.get(u, 0)} out | {started.get(u, 0)} in" for u in units]
