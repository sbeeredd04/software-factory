"""A tenant's account: what they owe in all, their statement and refunds of credit.

Balance: the totals of all their invoices minus all their payments and write-offs, plus
refunds. A positive balance is owed; a negative one is credit.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db import invoices_repo, payments_repo
from lockbay.db.connection import scalar
from lockbay.services import audit, credit, invoices, tenants


def balance_cents(conn, tenant_id: str) -> int:
    billed = sum(invoices.total(conn, row) for row in invoices_repo.for_tenant(conn, tenant_id))
    paid = sum(row["amount_cents"] for row in payments_repo.for_tenant(conn, tenant_id))
    refunded = sum(row["amount_cents"] for row in payments_repo.refunds_for(conn, tenant_id))
    written = sum(invoices_repo.written_off(conn, row["id"]) for row in invoices_repo.for_tenant(conn, tenant_id))
    return billed - paid + refunded - written


def balance(conn, tenant_id: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    cents = balance_cents(conn, tenant["id"])
    if cents > 0:
        return [f"{tenant['id']} owes {fmt(cents)}"]
    if cents < 0:
        return [f"{tenant['id']} has credit {fmt(-cents)}"]
    return [f"{tenant['id']} owes nothing"]


def statement(conn, tenant_id: str) -> list[str]:
    """Invoices (on their issue day), payments and refunds (on their day) in order, with a
    running balance. On the same day invoices come first, then payments, then refunds, then
    write-offs; then by number."""
    tenant = tenants.get(conn, tenant_id)
    entries = []
    for row in invoices_repo.for_tenant(conn, tenant["id"]):
        entries.append((row["issued_on"], 0, row["id"], f"invoice {row['id']}", invoices.total(conn, row)))
    for row in payments_repo.for_tenant(conn, tenant["id"]):
        entries.append((row["received_on"], 1, row["id"], f"payment {row['id']}", -row["amount_cents"]))
    for row in payments_repo.refunds_for(conn, tenant["id"]):
        entries.append((row["day"], 2, row["id"], f"refund {row['id']}", row["amount_cents"]))
    for row in invoices_repo.for_tenant(conn, tenant["id"]):
        written = invoices_repo.written_off(conn, row["id"])
        if written:
            entries.append((write_off_day(conn, row["id"]), 3, row["id"], f"write-off {row['id']}", -written))
    if not entries:
        return ["no activity"]
    running, out = 0, []
    for day, _, _, label, cents in sorted(entries):
        running += cents
        out.append(f"{day} | {label} | {fmt(cents)} | {fmt(running)}")
    return out


def write_off_day(conn, invoice_id: int) -> str:
    return scalar(conn, "SELECT day FROM write_offs WHERE invoice_id = ?", (invoice_id,))


def refund(conn, tenant_id: str, amount: str, day_text: str) -> list[str]:
    """Pay back unused credit, taken from the newest payments' leftovers first. One refund
    record is written per payment it draws on; the output names the first one."""
    tenant = tenants.get(conn, tenant_id)
    cents = parse_amount(amount)
    day = dates.parse_day(day_text).isoformat()
    available = credit.available(conn, tenant["id"])
    if cents > available:
        raise Refused(f"{tenant['id']} has only {fmt(available)} credit")
    left, refund_id = cents, None
    for payment, unused in reversed(payments_repo.with_credit(conn, tenant["id"])):
        if left <= 0:
            break
        part = min(unused, left)
        new_id = payments_repo.refund_insert(conn, tenant["id"], payment["id"], day, part)
        refund_id = refund_id or new_id
        left -= part
    audit.record(conn, day, "refund", f"{tenant['id']} {fmt(cents)}")
    return [f"refund {refund_id}: {fmt(cents)} to {tenant['id']}"]
