"""Rows of the invoices table, their lines and the amounts paid against them.

An invoice's charges are kept as an ordered list of lines in invoice_lines, each a label and
an amount. Deductions (the promotion, discounts) are negative lines. The total is the sum of
the lines. What has been paid is the sum of its allocations.
"""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one, scalar

LATE_FEE = "late fee"


def get(conn: sqlite3.Connection, invoice_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM invoices WHERE id = ?", (invoice_id,))


def for_lease_period(conn, lease_id: int, period: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM invoices WHERE lease_id = ? AND period = ?", (lease_id, period))


def insert(conn, *, lease_id: int, tenant_id: str, period: str, kind: str, issued_on: str, due_on: str,
           lines: list[tuple[str, int]]) -> int:
    cur = conn.execute(
        "INSERT INTO invoices (lease_id, tenant_id, period, kind, issued_on, due_on, late_fee_on)"
        " VALUES (?, ?, ?, ?, ?, ?, NULL)",
        (lease_id, tenant_id, period, kind, issued_on, due_on),
    )
    for label, cents in lines:
        add_line(conn, cur.lastrowid, label, cents)
    return cur.lastrowid


def lines(conn, invoice_id: int) -> list[tuple[str, int]]:
    rows = all_rows(conn, "SELECT label, amount_cents FROM invoice_lines WHERE invoice_id = ? ORDER BY position, id",
                    (invoice_id,))
    return [(row["label"], row["amount_cents"]) for row in rows]


def add_line(conn, invoice_id: int, label: str, cents: int) -> None:
    """Append a line at the end of the invoice."""
    position = scalar(conn, "SELECT MAX(position) FROM invoice_lines WHERE invoice_id = ?", (invoice_id,), 0) + 1
    conn.execute("INSERT INTO invoice_lines (invoice_id, position, label, amount_cents) VALUES (?, ?, ?, ?)",
                 (invoice_id, position, label, cents))


def line_total(conn, invoice_id: int, label: str) -> int:
    return scalar(conn, "SELECT SUM(amount_cents) FROM invoice_lines WHERE invoice_id = ? AND label = ?",
                  (invoice_id, label), 0)


def late_fee_of(conn, invoice_id: int) -> int:
    return line_total(conn, invoice_id, LATE_FEE)


def set_late_fee(conn, invoice_id: int, cents: int, day: str) -> None:
    add_line(conn, invoice_id, LATE_FEE, cents)
    conn.execute("UPDATE invoices SET late_fee_on = ? WHERE id = ?", (day, invoice_id))


def remove_late_fee(conn, invoice_id: int) -> None:
    conn.execute("DELETE FROM invoice_lines WHERE invoice_id = ? AND label = ?", (invoice_id, LATE_FEE))


def total_of(conn, row: sqlite3.Row) -> int:
    """What the invoice charges in all."""
    return scalar(conn, "SELECT SUM(amount_cents) FROM invoice_lines WHERE invoice_id = ?", (row["id"],), 0)


def paid_on(conn, invoice_id: int) -> int:
    return scalar(conn, "SELECT SUM(amount_cents) FROM allocations WHERE invoice_id = ?", (invoice_id,), 0)


def written_off(conn, invoice_id: int) -> int:
    return scalar(conn, "SELECT amount_cents FROM write_offs WHERE invoice_id = ?", (invoice_id,), 0)


def balance_of(conn, row: sqlite3.Row) -> int:
    return total_of(conn, row) - paid_on(conn, row["id"]) - written_off(conn, row["id"])


def for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM invoices WHERE tenant_id = ? ORDER BY due_on, id", (tenant_id,))


def for_lease(conn, lease_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM invoices WHERE lease_id = ? ORDER BY due_on, id", (lease_id,))


def all_invoices(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM invoices ORDER BY due_on, id")


def for_period(conn, period: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM invoices WHERE period = ? ORDER BY id", (period,))


def open_for_tenant(conn, tenant_id: str) -> list[sqlite3.Row]:
    """Invoices of the tenant with something left to pay, oldest due first (ties by number)."""
    return [row for row in for_tenant(conn, tenant_id) if balance_of(conn, row) > 0]
