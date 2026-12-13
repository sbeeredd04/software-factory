"""The tenants who owe the most on a day: the sum of their invoice balances for invoices due on
or before the day, largest first (ties by tenant id), at most --limit lines (default 10)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.core.money import fmt
from lockbay.db import tenants_repo
from lockbay.services import invoices


def owed_by(conn, tenant_id: str, day: str) -> int:
    return sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant_id)
               if row["due_on"] <= day)


def report(conn, day_text: str, limit_text: str | None) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    limit = 10
    if limit_text is not None:
        if not limit_text.isdigit() or int(limit_text) < 1:
            raise BadInput(f"limit must be a positive whole number: {limit_text!r}")
        limit = int(limit_text)
    rows = []
    for tenant in tenants_repo.listing(conn):
        owed = owed_by(conn, tenant["id"], day)
        if owed > 0:
            rows.append((-owed, tenant["id"], tenant["name"]))
    if not rows:
        return ["nobody owes"]
    return [f"{tid} | {name} | {fmt(-neg)}" for neg, tid, name in sorted(rows)[:limit]]
