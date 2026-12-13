"""Rows of the operations tables: letters, auctions, work orders and facility settings."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def letter_exists(conn: sqlite3.Connection, invoice_id: int, kind: str) -> bool:
    return one(conn, "SELECT 1 FROM letters WHERE invoice_id = ? AND kind = ?", (invoice_id, kind)) is not None


def letter_insert(conn, tenant_id: str, invoice_id: int, kind: str, day: str) -> int:
    cur = conn.execute("INSERT INTO letters (tenant_id, invoice_id, kind, day) VALUES (?, ?, ?, ?)",
                       (tenant_id, invoice_id, kind, day))
    return cur.lastrowid


def letters_for(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM letters WHERE tenant_id = ? ORDER BY day, id", (tenant_id,))


def auction_get(conn, auction_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM auctions WHERE id = ?", (auction_id,))


def auction_for_lease(conn, lease_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM auctions WHERE lease_id = ? AND status = 'scheduled'", (lease_id,))


def auction_insert(conn, lease_id: int, scheduled_on: str, auction_on: str) -> int:
    cur = conn.execute("INSERT INTO auctions (lease_id, scheduled_on, auction_on, status) VALUES (?, ?, ?, 'scheduled')",
                       (lease_id, scheduled_on, auction_on))
    return cur.lastrowid


def auction_close(conn, auction_id: int, status: str, day: str, proceeds: int | None) -> None:
    conn.execute("UPDATE auctions SET status = ?, closed_on = ?, proceeds_cents = ? WHERE id = ?",
                 (status, day, proceeds, auction_id))


def auctions(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM auctions ORDER BY auction_on, id")


def work_order_insert(conn, unit_id: str, day: str, text: str) -> int:
    cur = conn.execute("INSERT INTO work_orders (unit_id, opened_on, text) VALUES (?, ?, ?)", (unit_id, day, text))
    return cur.lastrowid


def work_order_get(conn, order_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM work_orders WHERE id = ?", (order_id,))


def work_order_close(conn, order_id: int, day: str) -> None:
    conn.execute("UPDATE work_orders SET closed_on = ? WHERE id = ?", (day, order_id))


def work_orders(conn, open_only: bool) -> list[sqlite3.Row]:
    sql = "SELECT * FROM work_orders"
    if open_only:
        sql += " WHERE closed_on IS NULL"
    return all_rows(conn, sql + " ORDER BY opened_on, id")


def setting(conn, key: str, default: str | None = None) -> str | None:
    row = one(conn, "SELECT value FROM settings WHERE key = ?", (key,))
    return row["value"] if row else default


def set_setting(conn, key: str, value: str) -> None:
    conn.execute("INSERT INTO settings (key, value) VALUES (?, ?)"
                 " ON CONFLICT(key) DO UPDATE SET value = excluded.value", (key, value))
