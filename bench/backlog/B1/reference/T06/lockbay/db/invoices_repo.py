"""Rows of the invoices table and the amounts paid against them.

An invoice's charges are kept in fixed columns: rent, the promotion (stored as a positive
amount and shown as a deduction), insurance, the one-time admin fee and the late fee. What has
been paid is the sum of its allocations.
"""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one, scalar

CHARGE_COLUMNS = ("rent_cents", "insurance_cents", "admin_fee_cents", "late_fee_cents")
# Discounts are stored as positive amounts and shown as deductions, ordered by label.
DISCOUNT_COLUMNS = {"autopay discount": "autopay_discount_cents", "military discount": "military_discount_cents"}


def get(conn: sqlite3.Connection, invoice_id: int) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM invoices WHERE id = ?", (invoice_id,))


def for_lease_period(conn, lease_id: int, period: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM invoices WHERE lease_id = ? AND period = ?", (lease_id, period))


def insert(conn, *, lease_id: int, tenant_id: str, period: str, kind: str, issued_on: str, due_on: str,
           rent_cents: int, promo_cents: int = 0, insurance_cents: int = 0, admin_fee_cents: int = 0,
           discounts: dict[str, int] | None = None) -> int:
    cur = conn.execute(
        "INSERT INTO invoices (lease_id, tenant_id, period, kind, issued_on, due_on, rent_cents, promo_cents,"
        " insurance_cents, admin_fee_cents, late_fee_cents, late_fee_on)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, NULL)",
        (lease_id, tenant_id, period, kind, issued_on, due_on, rent_cents, promo_cents, insurance_cents,
         admin_fee_cents),
    )
    for label, cents in (discounts or {}).items():
        conn.execute(f"UPDATE invoices SET {DISCOUNT_COLUMNS[label]} = ? WHERE id = ?", (cents, cur.lastrowid))
    return cur.lastrowid


def set_late_fee(conn, invoice_id: int, cents: int, day: str) -> None:
    conn.execute("UPDATE invoices SET late_fee_cents = ?, late_fee_on = ? WHERE id = ?", (cents, day, invoice_id))


def total_of(row: sqlite3.Row) -> int:
    """What the invoice charges in all."""
    return sum(row[c] for c in CHARGE_COLUMNS) - row["promo_cents"] - discount_total(row)


def discount_total(row: sqlite3.Row) -> int:
    return sum(row[c] for c in DISCOUNT_COLUMNS.values())


def paid_on(conn, invoice_id: int) -> int:
    return scalar(conn, "SELECT SUM(amount_cents) FROM allocations WHERE invoice_id = ?", (invoice_id,), 0)


def written_off(conn, invoice_id: int) -> int:
    return scalar(conn, "SELECT amount_cents FROM write_offs WHERE invoice_id = ?", (invoice_id,), 0)


def balance_of(conn, row: sqlite3.Row) -> int:
    return total_of(row) - paid_on(conn, row["id"]) - written_off(conn, row["id"])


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
