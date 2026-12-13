"""Payments received in a month, by method (cash, card, check), with counts and a total."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import payments_repo


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    rows = payments_repo.received_between(conn, first.isoformat(), dates.last_of_month(first).isoformat())
    lines = []
    for method in payments_repo.METHODS:
        mine = [row for row in rows if row["method"] == method]
        lines.append(f"{method} | {len(mine)} | {fmt(sum(row['amount_cents'] for row in mine))}")
    lines.append(f"total | {len(rows)} | {fmt(sum(row['amount_cents'] for row in rows))}")
    return lines
