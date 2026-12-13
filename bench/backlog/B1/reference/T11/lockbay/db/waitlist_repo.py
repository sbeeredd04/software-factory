"""Rows of the waitlist table."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def waitlist_insert(conn, tenant_id: str, size: str, day: str) -> int:
    cur = conn.execute("INSERT INTO waitlist (tenant_id, size, added_on) VALUES (?, ?, ?)", (tenant_id, size, day))
    return cur.lastrowid


def waitlist_for_size(conn, size: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM waitlist WHERE size = ? ORDER BY added_on, id", (size,))


def waitlist_all(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM waitlist ORDER BY size, added_on, id")


def waitlist_get(conn, entry_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM waitlist WHERE id = ?", (entry_id,))


def waitlist_delete(conn, entry_id: int) -> None:
    conn.execute("DELETE FROM waitlist WHERE id = ?", (entry_id,))


def waitlist_entry(conn, tenant_id: str, size: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM waitlist WHERE tenant_id = ? AND size = ?", (tenant_id, size))

