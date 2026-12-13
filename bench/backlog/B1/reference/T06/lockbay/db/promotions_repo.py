"""Rows of the promotions table."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one



def promo_get(conn: sqlite3.Connection, code: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM promotions WHERE code = ?", (code,))


def promo_insert(conn, code: str, percent: int, until_on: str | None, day: str) -> None:
    conn.execute("INSERT INTO promotions (code, percent, until_on, created_on) VALUES (?, ?, ?, ?)",
                 (code, percent, until_on, day))


def promo_list(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM promotions ORDER BY code")

