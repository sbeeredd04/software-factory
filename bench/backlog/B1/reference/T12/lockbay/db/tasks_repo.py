"""Rows of the tasks table (staff follow-ups)."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def insert(conn: sqlite3.Connection, tenant_id: str | None, due_on: str, text: str) -> int:
    cur = conn.execute("INSERT INTO tasks (tenant_id, due_on, text) VALUES (?, ?, ?)", (tenant_id, due_on, text))
    return cur.lastrowid


def get(conn, task_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM tasks WHERE id = ?", (task_id,))


def finish(conn, task_id: int, day: str) -> None:
    conn.execute("UPDATE tasks SET done_on = ? WHERE id = ?", (day, task_id))


def open_tasks(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM tasks WHERE done_on IS NULL ORDER BY due_on, id")


def for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM tasks WHERE tenant_id = ? ORDER BY due_on, id", (tenant_id,))
