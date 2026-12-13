"""Exporting payments to CSV for the bookkeeper.

Columns: id, received_on, tenant_id, method, amount (as 12.50), applied, credit.
With --month only that month's payments are written. Rows are in payment order.
"""
from __future__ import annotations

import csv
import io

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import payments_repo
from lockbay.db.connection import all_rows

COLUMNS = ("id", "received_on", "tenant_id", "method", "amount", "applied", "credit")


def export(conn, month: str | None) -> list[str]:
    rows = all_rows(conn, "SELECT * FROM payments ORDER BY id")
    if month:
        year, mon = dates.parse_month(month)
        key = f"{year:04d}-{mon:02d}"
        rows = [row for row in rows if row["received_on"].startswith(key)]
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows:
        credit = payments_repo.unallocated(conn, row["id"])
        applied = sum(a["amount_cents"] for a in payments_repo.allocations_for_payment(conn, row["id"]))
        writer.writerow([row["id"], row["received_on"], row["tenant_id"], row["method"],
                         fmt(row["amount_cents"]), fmt(applied), fmt(credit)])
    return buffer.getvalue().splitlines()
