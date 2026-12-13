"""Rows of the outbox (emails queued for sending) and of vendor gate codes."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def queued(conn: sqlite3.Connection, ref: str) -> bool:
    return one(conn, "SELECT 1 FROM outbox WHERE ref = ?", (ref,)) is not None


def queue(conn, day: str, tenant_id: str, email: str, subject: str, ref: str) -> int:
    cur = conn.execute("INSERT INTO outbox (day, tenant_id, email, subject, ref) VALUES (?, ?, ?, ?, ?)",
                       (day, tenant_id, email, subject, ref))
    return cur.lastrowid


def outbox(conn, day: str | None = None) -> list[sqlite3.Row]:
    if day:
        return all_rows(conn, "SELECT * FROM outbox WHERE day = ? ORDER BY id", (day,))
    return all_rows(conn, "SELECT * FROM outbox ORDER BY id")


def vendor_code_insert(conn, code: str, vendor: str, valid_from: str, valid_until: str) -> None:
    conn.execute("INSERT INTO vendor_codes (code, vendor, valid_from, valid_until) VALUES (?, ?, ?, ?)",
                 (code, vendor, valid_from, valid_until))


def vendor_code(conn, code: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM vendor_codes WHERE code = ?", (code,))


def vendor_codes(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM vendor_codes ORDER BY valid_from, code")
