"""Rent roll: every lease active on a day, by unit, with the monthly rate in effect that day,
and the total of those rates."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import leases_repo
from lockbay.services import rates


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    leases = sorted(leases_repo.active_on(conn, day), key=lambda row: row["unit_id"])
    if not leases:
        return ["no active leases"]
    lines, sum_cents = [], 0
    for lease in leases:
        rate = rates.rate_on(conn, lease, day)
        sum_cents += rate
        lines.append(f"{lease['unit_id']} | {lease['tenant_id']} | {fmt(rate)} | since {lease['start_on']}")
    lines.append(f"total | {fmt(sum_cents)}")
    return lines
