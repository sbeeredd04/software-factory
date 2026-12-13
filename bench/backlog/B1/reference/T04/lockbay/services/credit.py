"""Tenant credit: the part of their payments not yet allocated to an invoice.

Whenever a new invoice is created for a tenant, any credit they have is applied to it at once,
taking the oldest payment's leftover first, up to the invoice's total.
"""
from __future__ import annotations

from lockbay.db import invoices_repo, payments_repo


def apply_to_invoice(conn, tenant_id: str, invoice_id: int, day: str) -> int:
    """Allocate available credit to the invoice; returns the amount applied."""
    invoice = invoices_repo.get(conn, invoice_id)
    owed = invoices_repo.balance_of(conn, invoice)
    applied = 0
    for payment, left in payments_repo.with_credit(conn, tenant_id):
        if owed <= 0:
            break
        part = min(left, owed)
        payments_repo.allocate(conn, payment["id"], invoice_id, part, day)
        owed -= part
        applied += part
    return applied


def available(conn, tenant_id: str) -> int:
    return payments_repo.credit_of(conn, tenant_id)
