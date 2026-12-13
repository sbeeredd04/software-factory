"""Rows of the payments and allocations tables.

A payment is money received from a tenant. Allocations split payments over invoices. The part
of a payment that is not allocated is the tenant's credit.
"""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one, scalar

METHODS = ("cash", "card", "check")


def get(conn: sqlite3.Connection, payment_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM payments WHERE id = ?", (payment_id,))


def insert(conn, tenant_id: str, received_on: str, amount_cents: int, method: str) -> int:
    cur = conn.execute(
        "INSERT INTO payments (tenant_id, received_on, amount_cents, method) VALUES (?, ?, ?, ?)",
        (tenant_id, received_on, amount_cents, method),
    )
    return cur.lastrowid


def allocate(conn, payment_id: int, invoice_id: int, amount_cents: int, day: str) -> None:
    conn.execute(
        "INSERT INTO allocations (payment_id, invoice_id, amount_cents, applied_on) VALUES (?, ?, ?, ?)",
        (payment_id, invoice_id, amount_cents, day),
    )


def unallocated(conn, payment_id: int) -> int:
    amount = scalar(conn, "SELECT amount_cents FROM payments WHERE id = ?", (payment_id,), 0)
    used = scalar(conn, "SELECT SUM(amount_cents) FROM allocations WHERE payment_id = ?", (payment_id,), 0)
    refunded = scalar(conn, "SELECT SUM(amount_cents) FROM refunds WHERE payment_id = ?", (payment_id,), 0)
    return amount - used - refunded


def refund_insert(conn, tenant_id: str, payment_id: int, day: str, amount_cents: int) -> int:
    cur = conn.execute("INSERT INTO refunds (tenant_id, payment_id, day, amount_cents) VALUES (?, ?, ?, ?)",
                       (tenant_id, payment_id, day, amount_cents))
    return cur.lastrowid


def refunds_for(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM refunds WHERE tenant_id = ? ORDER BY day, id", (tenant_id,))


def for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM payments WHERE tenant_id = ? ORDER BY received_on, id", (tenant_id,))


def with_credit(conn, tenant_id: str) -> list[tuple[sqlite3.Row, int]]:
    """Payments of the tenant that still have an unallocated part, oldest first."""
    out = []
    for row in for_tenant(conn, tenant_id):
        left = unallocated(conn, row["id"])
        if left > 0:
            out.append((row, left))
    return out


def credit_of(conn, tenant_id: str) -> int:
    return sum(left for _, left in with_credit(conn, tenant_id))


def received_between(conn, first: str, last: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM payments WHERE received_on BETWEEN ? AND ? ORDER BY received_on, id",
                    (first, last))


def allocations_for_invoice(conn, invoice_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM allocations WHERE invoice_id = ? ORDER BY id", (invoice_id,))


def allocations_for_payment(conn, payment_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM allocations WHERE payment_id = ? ORDER BY id", (payment_id,))
