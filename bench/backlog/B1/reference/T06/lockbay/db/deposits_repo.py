"""Rows of bank deposits."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def undeposited(conn: sqlite3.Connection, day: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM payments WHERE method IN ('cash', 'check') AND received_on <= ?"
                          " AND id NOT IN (SELECT payment_id FROM deposit_items) ORDER BY received_on, id", (day,))


def insert(conn, day: str, cash: int, check: int) -> int:
    cur = conn.execute("INSERT INTO deposits (day, cash_cents, check_cents) VALUES (?, ?, ?)", (day, cash, check))
    return cur.lastrowid


def add_item(conn, deposit_id: int, payment_id: int) -> None:
    conn.execute("INSERT INTO deposit_items (deposit_id, payment_id) VALUES (?, ?)", (deposit_id, payment_id))


def get(conn, deposit_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM deposits WHERE id = ?", (deposit_id,))


def items(conn, deposit_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT p.* FROM payments p JOIN deposit_items d ON d.payment_id = p.id"
                          " WHERE d.deposit_id = ? ORDER BY p.received_on, p.id", (deposit_id,))


def listing(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM deposits ORDER BY id")
