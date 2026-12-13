"""Late fees of a month: fees charged (by the day they were charged), fees waived, and the
fees charged that month that are paid by now."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo
from lockbay.db.connection import all_rows, scalar
from lockbay.services import invoices


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    key = f"{year:04d}-{mon:02d}"
    rows = all_rows(conn, "SELECT * FROM invoices WHERE late_fee_on LIKE ?", (key + "-%",))
    fees = {row["id"]: invoices_repo.late_fee_of(conn, row["id"]) for row in rows}
    charged = [row for row in rows if fees[row["id"]] > 0]
    waived = scalar(conn, "SELECT SUM(amount_cents) FROM fee_waivers WHERE day LIKE ?", (key + "-%",), 0)
    waived_count = scalar(conn, "SELECT COUNT(*) FROM fee_waivers WHERE day LIKE ?", (key + "-%",), 0)
    paid = sum(fees[row["id"]] for row in charged if invoices.balance(conn, row) <= 0)
    return [
        f"charged | {len(charged)} | {fmt(sum(fees[row['id']] for row in charged))}",
        f"waived | {waived_count} | {fmt(waived)}",
        f"paid | {fmt(paid)}",
    ]
