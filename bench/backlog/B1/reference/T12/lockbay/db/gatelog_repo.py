"""Rows of the gate_log table: every gate check, allowed or not."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def gate_log_insert(conn, day: str, code: str, tenant_id: str | None, result: str) -> None:
    conn.execute("INSERT INTO gate_log (day, code, tenant_id, result) VALUES (?, ?, ?, ?)",
                 (day, code, tenant_id, result))


def gate_log(conn, day: str | None = None) -> list[sqlite3.Row]:
    if day:
        return all_rows(conn, "SELECT * FROM gate_log WHERE day = ? ORDER BY id", (day,))
    return all_rows(conn, "SELECT * FROM gate_log ORDER BY id")

