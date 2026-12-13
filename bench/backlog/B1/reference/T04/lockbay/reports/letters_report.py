"""Collection letters written in a month, by kind (late notice, overlock notice, lien notice),
with the number of tenants they went to."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db.connection import all_rows

KINDS = ("late notice", "overlock notice", "lien notice")


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    key = f"{year:04d}-{mon:02d}"
    rows = all_rows(conn, "SELECT * FROM letters WHERE day LIKE ?", (key + "-%",))
    if not rows:
        return ["no letters"]
    lines = []
    for kind in KINDS:
        group = [row for row in rows if row["kind"] == kind]
        lines.append(f"{kind} | {len(group)} letters | {len({row['tenant_id'] for row in group})} tenants")
    return lines
