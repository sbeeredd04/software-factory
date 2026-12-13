"""Concessions: promotion discounts given on invoices of a month, per code, by code."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, leases_repo


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    period = f"{year:04d}-{mon:02d}"
    given: dict[str, list[int]] = {}
    for row in invoices_repo.for_period(conn, period):
        promo = -invoices_repo.line_total(conn, row["id"], "promotion")
        if not promo:
            continue
        code = leases_repo.get(conn, row["lease_id"])["promo_code"] or "-"
        given.setdefault(code, []).append(promo)
    if not given:
        return ["no concessions"]
    lines = [f"{code} | {len(v)} invoices | {fmt(sum(v))}" for code, v in sorted(given.items())]
    lines.append(f"total | {fmt(sum(sum(v) for v in given.values()))}")
    return lines
