"""Rows of the units table."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def get(conn: sqlite3.Connection, unit_id: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM units WHERE id = ?", (unit_id,))


def insert(conn, unit_id: str, size: str, width: int, depth: int, climate: bool, rate_cents: int, day: str) -> None:
    conn.execute(
        "INSERT INTO units (id, size, width_ft, depth_ft, climate, rate_cents, status, created_on)"
        " VALUES (?, ?, ?, ?, ?, ?, 'available', ?)",
        (unit_id, size, width, depth, 1 if climate else 0, rate_cents, day),
    )


def set_status(conn, unit_id: str, status: str) -> None:
    conn.execute("UPDATE units SET status = ? WHERE id = ?", (status, unit_id))


def set_rate(conn, unit_id: str, rate_cents: int) -> None:
    conn.execute("UPDATE units SET rate_cents = ? WHERE id = ?", (rate_cents, unit_id))


def listing(conn, size: str | None = None, status: str | None = None, climate: bool | None = None):
    sql, params = "SELECT * FROM units WHERE 1 = 1", []
    if size:
        sql += " AND size = ?"
        params.append(size)
    if status:
        sql += " AND status = ?"
        params.append(status)
    if climate is not None:
        sql += " AND climate = ?"
        params.append(1 if climate else 0)
    return all_rows(conn, sql + " ORDER BY id", params)


def count_by_size(conn) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    for row in all_rows(conn, "SELECT size, status, COUNT(*) AS n FROM units GROUP BY size, status"):
        out.setdefault(row["size"], {})[row["status"]] = row["n"]
    return out
