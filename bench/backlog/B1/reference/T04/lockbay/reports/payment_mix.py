"""Payment mix: the payments received in a month grouped by method, with the count and the sum
of each method, the largest sum first (ties by method name), and a total line."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    last = dates.last_of_month(first)
    rows = all_rows(conn, "SELECT method, COUNT(*) AS n, SUM(amount_cents) AS cents FROM payments "
                          "WHERE received_on BETWEEN ? AND ? GROUP BY method",
                    (first.isoformat(), last.isoformat()))
    if not rows:
        return ["no payments"]
    ordered = sorted(rows, key=lambda row: (-row["cents"], row["method"]))
    lines = [f"{row['method']} | {row['n']} | {fmt(row['cents'])}" for row in ordered]
    lines.append(f"total | {sum(row['n'] for row in rows)} | {fmt(sum(row['cents'] for row in rows))}")
    return lines
