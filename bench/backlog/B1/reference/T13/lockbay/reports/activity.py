"""Move-ins and move-outs in a month, in day order (move-ins first on the same day)."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.db import leases_repo


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon).isoformat()
    last = dates.last_of_month(dates.first_of(year, mon)).isoformat()
    events = []
    for lease in leases_repo.listing(conn):
        if first <= lease["start_on"] <= last:
            events.append((lease["start_on"], 0, lease["id"], f"move-in | {lease['unit_id']} | {lease['tenant_id']}"))
        if lease["end_on"] and first <= lease["end_on"] <= last:
            events.append((lease["end_on"], 1, lease["id"], f"move-out | {lease['unit_id']} | {lease['tenant_id']}"))
    if not events:
        return ["no activity"]
    ins = sum(1 for e in events if e[1] == 0)
    outs = len(events) - ins
    lines = [f"{day} | {text}" for day, _, _, text in sorted(events)]
    lines.append(f"net | {ins - outs:+d}")
    return lines
