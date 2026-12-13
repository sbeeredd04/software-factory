"""Rows of the leads table (people who asked about renting but are not tenants yet)."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def insert(conn: sqlite3.Connection, name: str, email: str, source: str, size: str | None, day: str,
           referrer_id: str | None = None) -> int:
    cur = conn.execute("INSERT INTO leads (name, email, source, size, added_on, status, referrer_id)"
                       " VALUES (?, ?, ?, ?, ?, 'open', ?)", (name, email, source, size, day, referrer_id))
    return cur.lastrowid


def get(conn, lead_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM leads WHERE id = ?", (lead_id,))


def close(conn, lead_id: int, status: str, day: str, tenant_id: str | None) -> None:
    conn.execute("UPDATE leads SET status = ?, closed_on = ?, tenant_id = ? WHERE id = ?",
                 (status, day, tenant_id, lead_id))


def listing(conn, status: str | None = None) -> list[sqlite3.Row]:
    if status:
        return all_rows(conn, "SELECT * FROM leads WHERE status = ? ORDER BY added_on, id", (status,))
    return all_rows(conn, "SELECT * FROM leads ORDER BY added_on, id")


def between(conn, first: str, last: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM leads WHERE added_on BETWEEN ? AND ? ORDER BY added_on, id", (first, last))
