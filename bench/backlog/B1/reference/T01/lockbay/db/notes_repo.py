"""Rows of the notes table (free text notes on tenants)."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def note_insert(conn, tenant_id: str, day: str, text: str) -> int:
    cur = conn.execute("INSERT INTO notes (tenant_id, day, text) VALUES (?, ?, ?)", (tenant_id, day, text))
    return cur.lastrowid


def notes_for(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM notes WHERE tenant_id = ? ORDER BY day, id", (tenant_id,))

