"""Rows of the rate_changes table (scheduled rent increases of leases)."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def rate_changes_for(conn, lease_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM rate_changes WHERE lease_id = ? ORDER BY effective_on, id", (lease_id,))


def rate_change_insert(conn, lease_id: int, rate_cents: int, notice_on: str, effective_on: str) -> int:
    cur = conn.execute(
        "INSERT INTO rate_changes (lease_id, rate_cents, notice_on, effective_on) VALUES (?, ?, ?, ?)",
        (lease_id, rate_cents, notice_on, effective_on),
    )
    return cur.lastrowid

