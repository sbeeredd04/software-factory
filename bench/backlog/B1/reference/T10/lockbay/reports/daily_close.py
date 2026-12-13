"""Daily close: money taken on a day, by method, from payments and retail sales, with totals.
Methods with nothing taken are left out. Refunds paid out that day are shown as one negative
line."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import payments_repo, retail_repo
from lockbay.db.connection import scalar


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    by_method: dict[str, int] = {}
    for row in payments_repo.received_between(conn, day, day):
        key = f"payments {row['method']}"
        by_method[key] = by_method.get(key, 0) + row["amount_cents"]
    for row in retail_repo.sales_on(conn, day):
        key = f"sales {row['method']}"
        by_method[key] = by_method.get(key, 0) + row["subtotal_cents"] + row["tax_cents"]
    refunds = scalar(conn, "SELECT SUM(amount_cents) FROM refunds WHERE day = ?", (day,), 0)
    if not by_method and not refunds:
        return ["nothing taken"]
    lines = [f"{key} | {fmt(cents)}" for key, cents in sorted(by_method.items())]
    if refunds:
        lines.append(f"refunds | {fmt(-refunds)}")
    lines.append(f"total | {fmt(sum(by_method.values()) - refunds)}")
    return lines
