"""Rate gap: open leases paying less than their unit's street rate today.

Each line: lease, unit, tenant, lease rate, street rate, gap. Largest gap first, then by lease.
These are the candidates for a rate increase (see rates.py). A total of the gaps follows.
"""
from __future__ import annotations

from lockbay.core.money import fmt
from lockbay.db.connection import all_rows


def report(conn) -> list[str]:
    rows = all_rows(conn, "SELECT l.id, l.unit_id, l.tenant_id, l.rate_cents AS lease_rate,"
                          " u.rate_cents AS street FROM leases l JOIN units u ON u.id = l.unit_id"
                          " WHERE l.end_on IS NULL")
    gaps = [(row["street"] - row["lease_rate"], row) for row in rows if row["street"] > row["lease_rate"]]
    if not gaps:
        return ["no lease below street rate"]
    gaps.sort(key=lambda item: (-item[0], item[1]["id"]))
    lines = [f"{row['id']} | {row['unit_id']} | {row['tenant_id']} | {fmt(row['lease_rate'])} | "
             f"{fmt(row['street'])} | {fmt(gap)}" for gap, row in gaps]
    lines.append(f"total | {fmt(sum(gap for gap, _ in gaps))}")
    return lines
