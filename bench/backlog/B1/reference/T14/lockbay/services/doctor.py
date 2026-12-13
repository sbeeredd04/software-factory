"""Consistency checks over the whole database. Reports problems; never changes anything."""
from __future__ import annotations

from lockbay.db import invoices_repo, leases_repo, payments_repo, tenants_repo, units_repo
from lockbay.db.connection import all_rows
from lockbay.services import invoices


def unit_problems(conn) -> list[str]:
    out = []
    for unit in units_repo.listing(conn):
        lease = leases_repo.open_for_unit(conn, unit["id"])
        if unit["status"] == "occupied" and lease is None:
            out.append(f"unit {unit['id']} is occupied without an open lease")
        if unit["status"] == "available" and lease is not None:
            out.append(f"unit {unit['id']} is available but lease {lease['id']} is open")
    return out


def money_problems(conn) -> list[str]:
    out = []
    for row in invoices_repo.all_invoices(conn):
        if invoices.balance(conn, row) < 0:
            out.append(f"invoice {row['id']} is paid more than its total")
    for tenant in tenants_repo.listing(conn):
        for payment in payments_repo.for_tenant(conn, tenant["id"]):
            if payments_repo.unallocated(conn, payment["id"]) < 0:
                out.append(f"payment {payment['id']} is allocated more than its amount")
    return out


def plan_problems(conn) -> list[str]:
    out = []
    for row in all_rows(conn, "SELECT * FROM payment_plans WHERE status = 'active'"):
        covered = all_rows(conn, "SELECT invoice_id FROM plan_invoices WHERE plan_id = ?", (row["id"],))
        if not covered:
            out.append(f"payment plan {row['id']} covers no invoice")
    return out


def deposit_problems(conn) -> list[str]:
    out = []
    for row in all_rows(conn, "SELECT p.id, p.method FROM payments p JOIN deposit_items d ON d.payment_id = p.id"):
        if row["method"] not in ("cash", "check"):
            out.append(f"payment {row['id']} ({row['method']}) is in a bank deposit")
    for row in all_rows(conn, "SELECT w.invoice_id, w.amount_cents FROM write_offs w"):
        invoice = invoices_repo.get(conn, row["invoice_id"])
        if row["amount_cents"] > invoices_repo.total_of(conn, invoice):
            out.append(f"invoice {row['invoice_id']} is written off for more than its total")
    return out


def run(conn) -> list[str]:
    problems = unit_problems(conn) + money_problems(conn) + plan_problems(conn) + deposit_problems(conn)
    return problems or ["ok"]
