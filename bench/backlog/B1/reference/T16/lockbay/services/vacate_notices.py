"""Notices to vacate: a tenant tells us when they plan to leave.

`give-notice LEASE --on DAY` records the notice on an open lease. The planned move-out is the
last day of the month in which DAY plus 10 days falls. A lease takes one notice only. A notice is
recorded whatever the tenant owes; when invoices with a balance were due before DAY, the output
warns how much is overdue. The billing run does not
bill a lease for months that begin after its planned move-out (see leases_repo.billable_for).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.core.money import fmt
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, invoices, leases

NOTICE_DAYS = 10


def planned_day(day) -> str:
    return dates.last_of_month(dates.add_days(day, NOTICE_DAYS)).isoformat()


def overdue_cents(conn, tenant_id: str, day: str) -> int:
    return sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant_id) if row["due_on"] < day)


def give(conn, lease_id: int, day_text: str) -> list[str]:
    lease = leases.get(conn, lease_id)
    day = dates.parse_day(day_text)
    if lease["end_on"] is not None:
        raise Refused(f"lease {lease_id} already ended on {lease['end_on']}")
    if one(conn, "SELECT lease_id FROM vacate_notices WHERE lease_id = ?", (lease_id,)) is not None:
        raise Refused(f"lease {lease_id} already has a notice")
    planned = planned_day(day)
    conn.execute("INSERT INTO vacate_notices (lease_id, given_on, planned_on) VALUES (?, ?, ?)",
                 (lease_id, day.isoformat(), planned))
    audit.record(conn, day.isoformat(), "give-notice", f"lease {lease_id} {planned}")
    lines = [f"lease {lease_id}: notice given on {day.isoformat()}, moving out on {planned}"]
    overdue = overdue_cents(conn, lease["tenant_id"], day.isoformat())
    if overdue > 0:
        lines.append(f"warning: {lease['tenant_id']} owes {fmt(overdue)} overdue")
    return lines


def listing(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = all_rows(conn, "SELECT n.planned_on, l.* FROM vacate_notices n JOIN leases l ON l.id = n.lease_id"
                          " WHERE l.end_on IS NULL AND n.planned_on >= ? ORDER BY n.planned_on, l.id", (day,))
    if not rows:
        return ["no notices"]
    return [f"{row['id']} | {row['unit_id']} | {row['tenant_id']} | {row['planned_on']}" for row in rows]
