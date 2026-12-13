"""Invoice export for the accountant: one row per invoice of a month, by invoice number.

Columns: invoice,tenant,unit,period,due,total,paid,balance (amounts with two decimals).
"""
from __future__ import annotations

import csv
from pathlib import Path

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, leases_repo
from lockbay.services import invoices

HEADER = ["invoice", "tenant", "unit", "period", "due", "total", "paid", "balance"]


def export(conn, month: str, path: str) -> list[str]:
    year, mon = dates.parse_month(month)
    period = f"{year:04d}-{mon:02d}"
    rows = invoices_repo.for_period(conn, period)
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        for row in rows:
            lease = leases_repo.get(conn, row["lease_id"])
            paid = invoices_repo.paid_on(conn, row["id"])
            total = invoices.total(conn, row)
            writer.writerow([row["id"], row["tenant_id"], lease["unit_id"], row["period"], row["due_on"],
                             fmt(total), fmt(paid), fmt(total - paid)])
    noun = "invoice" if len(rows) == 1 else "invoices"
    return [f"exported {len(rows)} {noun}"]
