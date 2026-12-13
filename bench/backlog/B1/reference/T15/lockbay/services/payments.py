"""Payments received from tenants.

A payment is applied at once to the tenant's invoices that still have a balance, oldest due
day first (equal due days: lower invoice number first), each invoice being paid in full before
the next. The desk cannot take more than the tenant owes on all their invoices. What is left
over from other payments (such as an autopay charge) is kept as credit and applied to the tenant's next invoice when it
is created (see credit.py).
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import payments_repo
from lockbay.services import audit, invoices, tenants


def parse_method(text: str | None) -> str:
    value = (text or "cash").strip().lower()
    if value not in payments_repo.METHODS:
        raise BadInput(f"bad payment method: {text!r}")
    return value


def pay(conn, tenant_id: str, amount: str, day: str, method: str | None) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    cents = parse_amount(amount)
    received = dates.parse_day(day).isoformat()
    how = parse_method(method)
    owed = sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant["id"]))
    if cents > owed:
        raise Refused(f"{tenant['id']} owes {fmt(owed)}")
    payment_id = payments_repo.insert(conn, tenant["id"], received, cents, how)
    applied = allocate(conn, tenant["id"], payment_id, cents, received)
    audit.record(conn, received, "payment", f"{tenant['id']} {fmt(cents)} {how}")
    return [f"payment {payment_id}: {fmt(applied)} applied, {fmt(cents - applied)} credit"]


def allocate(conn, tenant_id: str, payment_id: int, cents: int, day: str) -> int:
    """Spread cents over the open invoices; returns what was applied."""
    left = cents
    for row in invoices.open_invoices(conn, tenant_id):
        if left <= 0:
            break
        part = min(left, invoices.balance(conn, row))
        payments_repo.allocate(conn, payment_id, row["id"], part, day)
        left -= part
    return cents - left


def listing(conn, tenant_id: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    rows = payments_repo.for_tenant(conn, tenant["id"])
    if not rows:
        return ["no payments"]
    return [f"{row['id']} | {row['received_on']} | {fmt(row['amount_cents'])} | {row['method']}" for row in rows]
