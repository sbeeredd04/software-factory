"""How each promotion did: move-ins that used it, the discount it gave on their move-in
invoices, and how many of those leases are still open. Promotions never used are listed with
zeros. Ordered by code."""
from __future__ import annotations

from lockbay.core.money import fmt
from lockbay.db import invoices_repo, promotions_repo
from lockbay.db.connection import all_rows


def report(conn) -> list[str]:
    promos = promotions_repo.promo_list(conn)
    if not promos:
        return ["no promotions"]
    lines = []
    for promo in sorted(promos, key=lambda row: row["code"]):
        leases = all_rows(conn, "SELECT * FROM leases WHERE promo_code = ?", (promo["code"],))
        given = 0
        for lease in leases:
            rows = all_rows(conn, "SELECT id FROM invoices WHERE lease_id = ? AND kind = 'move-in'", (lease["id"],))
            given -= sum(invoices_repo.line_total(conn, row["id"], "promotion") for row in rows)
        still = sum(1 for lease in leases if lease["end_on"] is None)
        lines.append(f"{promo['code']} | {len(leases)} move-ins | {fmt(given)} | {still} still here")
    return lines
