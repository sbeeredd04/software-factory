"""Rows of the locks table: the facility's overlock padlocks and where each one is."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def insert(conn: sqlite3.Connection, serial: str) -> None:
    conn.execute("INSERT INTO locks (serial, unit_id, placed_on) VALUES (?, NULL, NULL)", (serial,))


def get(conn, serial: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM locks WHERE serial = ?", (serial,))


def on_unit(conn, unit_id: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM locks WHERE unit_id = ?", (unit_id,))


def free(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM locks WHERE unit_id IS NULL ORDER BY serial")


def placed(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM locks WHERE unit_id IS NOT NULL ORDER BY unit_id")


def place(conn, serial: str, unit_id: str | None, day: str | None) -> None:
    conn.execute("UPDATE locks SET unit_id = ?, placed_on = ? WHERE serial = ?", (unit_id, day, serial))


def all_locks(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM locks ORDER BY serial")
