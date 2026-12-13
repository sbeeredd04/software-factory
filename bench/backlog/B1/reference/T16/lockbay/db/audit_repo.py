"""Rows of the audit_log table: one line per change made by a command."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def audit_insert(conn, day: str, action: str, detail: str) -> None:
    conn.execute("INSERT INTO audit_log (day, action, detail) VALUES (?, ?, ?)", (day, action, detail))


def audit_latest(conn, limit: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,))
