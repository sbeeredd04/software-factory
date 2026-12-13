"""Why tenants leave.

After a move-out, the desk records one reason per lease: moving away, no longer needed, price,
service, bought a house, or other. `move-out-reasons --from DAY --to DAY` counts the reasons of
the leases that ended between those days, most frequent first (ties by reason), with the
number of ended leases that have no reason recorded.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, leases

REASONS = ("moving away", "no longer needed", "price", "service", "bought a house", "other")


def record(conn, lease_id: int, reason_text: str, day: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    reason = " ".join((reason_text or "").lower().split())
    if reason not in REASONS:
        raise BadInput(f"reason must be one of: {', '.join(REASONS)}")
    if lease["end_on"] is None:
        raise Refused(f"lease {lease_id} has not ended")
    if one(conn, "SELECT 1 FROM move_out_reasons WHERE lease_id = ?", (lease_id,)) is not None:
        raise Refused(f"lease {lease_id} already has a reason")
    conn.execute("INSERT INTO move_out_reasons (lease_id, reason) VALUES (?, ?)", (lease_id, reason))
    audit.record(conn, day, "move-out-reason", f"lease {lease_id} {reason}")
    return [f"lease {lease_id}: {reason}"]


def report(conn, first_text: str, last_text: str) -> list[str]:
    first = dates.parse_day(first_text).isoformat()
    last = dates.parse_day(last_text).isoformat()
    if last < first:
        raise BadInput("--to is before --from")
    rows = all_rows(conn, "SELECT l.id, r.reason FROM leases l LEFT JOIN move_out_reasons r ON r.lease_id = l.id"
                          " WHERE l.end_on BETWEEN ? AND ?", (first, last))
    if not rows:
        return ["no move-outs"]
    counts: dict[str, int] = {}
    missing = 0
    for row in rows:
        if row["reason"] is None:
            missing += 1
        else:
            counts[row["reason"]] = counts.get(row["reason"], 0) + 1
    lines = [f"{reason} | {n}" for reason, n in sorted(counts.items(), key=lambda item: (-item[1], item[0]))]
    lines.append(f"no reason | {missing}")
    return lines
