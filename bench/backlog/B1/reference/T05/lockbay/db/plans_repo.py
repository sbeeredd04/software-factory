"""Rows of payment plans and the invoices each plan covers."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def get(conn: sqlite3.Connection, plan_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM payment_plans WHERE id = ?", (plan_id,))


def insert(conn, tenant_id: str, day: str, amount_cents: int, installments: int) -> int:
    cur = conn.execute("INSERT INTO payment_plans (tenant_id, made_on, amount_cents, installments)"
                       " VALUES (?, ?, ?, ?)", (tenant_id, day, amount_cents, installments))
    return cur.lastrowid


def cover(conn, plan_id: int, invoice_id: int) -> None:
    conn.execute("INSERT INTO plan_invoices (plan_id, invoice_id) VALUES (?, ?)", (plan_id, invoice_id))


def covered(conn, plan_id: int) -> list[int]:
    rows = all_rows(conn, "SELECT invoice_id FROM plan_invoices WHERE plan_id = ? ORDER BY invoice_id", (plan_id,))
    return [row["invoice_id"] for row in rows]


def active_for_tenant(conn, tenant_id: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM payment_plans WHERE tenant_id = ? AND status = 'active'", (tenant_id,))


def active_for_invoice(conn, invoice_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT p.* FROM payment_plans p JOIN plan_invoices c ON c.plan_id = p.id"
                     " WHERE c.invoice_id = ? AND p.status = 'active'", (invoice_id,))


def close(conn, plan_id: int, status: str, day: str) -> None:
    conn.execute("UPDATE payment_plans SET status = ?, closed_on = ? WHERE id = ?", (status, day, plan_id))


def listing(conn, status: str | None = None) -> list[sqlite3.Row]:
    if status:
        return all_rows(conn, "SELECT * FROM payment_plans WHERE status = ? ORDER BY id", (status,))
    return all_rows(conn, "SELECT * FROM payment_plans ORDER BY id")
