"""Rows of the claims table (protection plan claims)."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows


def insert(conn: sqlite3.Connection, lease_id: int, day: str, asked: int, approved: int, plan: str) -> int:
    cur = conn.execute("INSERT INTO claims (lease_id, day, asked_cents, approved_cents, plan) VALUES (?, ?, ?, ?, ?)",
                       (lease_id, day, asked, approved, plan))
    return cur.lastrowid


def for_lease(conn, lease_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM claims WHERE lease_id = ? ORDER BY day, id", (lease_id,))


def approved_in_year(conn, lease_id: int, year: int) -> int:
    rows = all_rows(conn, "SELECT approved_cents FROM claims WHERE lease_id = ? AND substr(day, 1, 4) = ?",
                    (lease_id, f"{year:04d}"))
    return sum(row["approved_cents"] for row in rows)
