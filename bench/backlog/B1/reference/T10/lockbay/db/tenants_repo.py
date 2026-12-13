"""Rows of the tenants table."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def get(conn: sqlite3.Connection, tenant_id: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM tenants WHERE id = ?", (tenant_id,))


def by_gate_code(conn, code: str) -> sqlite3.Row | None:
    """The tenant that was given this code, live or revoked."""
    return one(conn, "SELECT t.* FROM tenants t JOIN gate_codes g ON g.tenant_id = t.id WHERE g.code = ?", (code,))


def gate_code_row(conn, code: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM gate_codes WHERE code = ?", (code,))


def live_codes(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM gate_codes WHERE tenant_id = ? AND revoked_on IS NULL ORDER BY code",
                    (tenant_id,))


def gate_code_insert(conn, code: str, tenant_id: str, label: str, day: str) -> None:
    conn.execute("INSERT INTO gate_codes (code, tenant_id, label, issued_on) VALUES (?, ?, ?, ?)",
                 (code, tenant_id, label, day))


def insert(conn, tenant_id: str, name: str, email: str, phone: str | None, gate_code: str, day: str) -> None:
    conn.execute(
        "INSERT INTO tenants (id, name, email, phone, gate_code, created_on) VALUES (?, ?, ?, ?, ?, ?)",
        (tenant_id, name, email, phone, gate_code, day),
    )
    gate_code_insert(conn, gate_code, tenant_id, "primary", day)


def update_contact(conn, tenant_id: str, email: str | None, phone: str | None) -> None:
    if email is not None:
        conn.execute("UPDATE tenants SET email = ? WHERE id = ?", (email, tenant_id))
    if phone is not None:
        conn.execute("UPDATE tenants SET phone = ? WHERE id = ?", (phone, tenant_id))


def listing(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM tenants ORDER BY id")


def next_counter(conn, name: str, start: int) -> int:
    """Increment and return a named counter (created at start when missing)."""
    row = one(conn, "SELECT value FROM counters WHERE name = ?", (name,))
    if row is None:
        value = start + 1
        conn.execute("INSERT INTO counters (name, value) VALUES (?, ?)", (name, value))
    else:
        value = row["value"] + 1
        conn.execute("UPDATE counters SET value = ? WHERE name = ?", (value, name))
    return value
