"""Rows of the leases table. A lease is active on a day when it started on or before that day
and has no end day or ends on or after it."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def get(conn: sqlite3.Connection, lease_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM leases WHERE id = ?", (lease_id,))


def insert(conn, unit_id: str, tenant_id: str, start_on: str, rate_cents: int,
           insurance_plan: str | None, promo_code: str | None) -> int:
    cur = conn.execute(
        "INSERT INTO leases (unit_id, tenant_id, start_on, end_on, rate_cents, insurance_plan, promo_code)"
        " VALUES (?, ?, ?, NULL, ?, ?, ?)",
        (unit_id, tenant_id, start_on, rate_cents, insurance_plan, promo_code),
    )
    return cur.lastrowid


def end(conn, lease_id: int, end_on: str) -> None:
    conn.execute("UPDATE leases SET end_on = ? WHERE id = ?", (end_on, lease_id))


def set_insurance(conn, lease_id: int, plan: str | None) -> None:
    conn.execute("UPDATE leases SET insurance_plan = ? WHERE id = ?", (plan, lease_id))


def open_for_unit(conn, unit_id: str) -> sqlite3.Row | None:
    """The lease of the unit that has not ended yet, if any."""
    return one(conn, "SELECT * FROM leases WHERE unit_id = ? AND end_on IS NULL", (unit_id,))


def for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM leases WHERE tenant_id = ? ORDER BY id", (tenant_id,))


def open_for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM leases WHERE tenant_id = ? AND end_on IS NULL ORDER BY id",
                    (tenant_id,))


def active_on(conn, day: str) -> list[sqlite3.Row]:
    return all_rows(
        conn,
        "SELECT * FROM leases WHERE start_on <= ? AND (end_on IS NULL OR end_on >= ?) ORDER BY id",
        (day, day),
    )


def billable_for(conn, first_day: str) -> list[sqlite3.Row]:
    """Leases that started before first_day and had not ended before it, leaving out those whose
    planned move-out (notice to vacate) is before first_day."""
    return all_rows(
        conn,
        "SELECT * FROM leases WHERE start_on < ? AND (end_on IS NULL OR end_on >= ?)"
        " AND NOT EXISTS (SELECT 1 FROM vacate_notices n WHERE n.lease_id = leases.id AND n.planned_on < ?)"
        " ORDER BY id",
        (first_day, first_day, first_day),
    )


def listing(conn, open_only: bool = False) -> list[sqlite3.Row]:
    sql = "SELECT * FROM leases"
    if open_only:
        sql += " WHERE end_on IS NULL"
    return all_rows(conn, sql + " ORDER BY id")
