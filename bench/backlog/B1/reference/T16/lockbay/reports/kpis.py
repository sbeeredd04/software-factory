"""KPI summary: the weekly numbers on one screen.

Unit counts are the units' status now; held counts the units with a hold in force on DAY.
Occupancy is occupied units times 100 divided by the units not out of service, rounded down.
Notices counts open leases planned to move out on DAY or later; overdue sums the balances of
invoices due before DAY.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo
from lockbay.db.connection import one
from lockbay.services import holds, invoices, units


def _count(conn, sql: str, params=()) -> int:
    return one(conn, sql, params)[0]


def occupancy_percent(occupied: int, in_service: int) -> int:
    return occupied * 100 // in_service if in_service else 0


def report(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    total = _count(conn, "SELECT COUNT(*) FROM units")
    occupied = _count(conn, "SELECT COUNT(*) FROM units WHERE status = ?", (units.OCCUPIED,))
    out = _count(conn, "SELECT COUNT(*) FROM units WHERE status = ?", (units.OUT_OF_SERVICE,))
    held = _count(conn, f"SELECT COUNT(DISTINCT unit_id) FROM holds WHERE {holds.IN_FORCE}", {"day": day})
    on_autopay = _count(conn, "SELECT COUNT(*) FROM autopay")
    notices = _count(conn, "SELECT COUNT(*) FROM vacate_notices n JOIN leases l ON l.id = n.lease_id"
                           " WHERE l.end_on IS NULL AND n.planned_on >= ?", (day,))
    overdue = sum(invoices.balance(conn, row) for row in invoices_repo.all_invoices(conn) if row["due_on"] < day)
    return [f"units | {total}", f"occupied | {occupied}", f"out of service | {out}", f"held | {held}",
            f"occupancy | {occupancy_percent(occupied, total - out)}%", f"autopay | {on_autopay}",
            f"notices | {notices}", f"overdue | {fmt(overdue)}"]
