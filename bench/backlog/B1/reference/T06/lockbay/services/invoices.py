"""Invoices: creating them, their lines and the per-tenant invoice list.

An invoice belongs to one lease and one month (its period). Lines with a zero amount are not
shown, except rent. A promotion is shown as a negative line.

Discounts: each is a negative line worked out from the rent line alone (before the promotion or
any other discount), rounded down to the cent. Discount lines come right after the promotion
(or after rent when there is none), ordered by label.
"""
from __future__ import annotations

from lockbay.core.errors import NotFound
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, leases_repo
from lockbay.services import credit


def create(conn, *, lease, period: str, kind: str, issued_on: str, due_on: str, rent_cents: int,
           promo_cents: int = 0, insurance_cents: int = 0, admin_fee_cents: int = 0,
           discounts: dict[str, int] | None = None) -> int:
    """Insert an invoice and apply the tenant's credit to it."""
    invoice_id = invoices_repo.insert(
        conn, lease_id=lease["id"], tenant_id=lease["tenant_id"], period=period, kind=kind,
        issued_on=issued_on, due_on=due_on, rent_cents=rent_cents, promo_cents=promo_cents,
        insurance_cents=insurance_cents, admin_fee_cents=admin_fee_cents, discounts=discounts)
    credit.apply_to_invoice(conn, lease["tenant_id"], invoice_id, issued_on)
    return invoice_id


def get(conn, invoice_id: int):
    row = invoices_repo.get(conn, invoice_id)
    if row is None:
        raise NotFound(f"no invoice {invoice_id}")
    return row


def lines_of(row) -> list[tuple[str, int]]:
    """(label, cents) for each charge of the invoice, in display order."""
    lease_promo = row["promo_cents"]
    out = [("rent", row["rent_cents"])]
    if lease_promo:
        out.append(("promotion", -lease_promo))
    for label in sorted(invoices_repo.DISCOUNT_COLUMNS):
        if row[invoices_repo.DISCOUNT_COLUMNS[label]]:
            out.append((label, -row[invoices_repo.DISCOUNT_COLUMNS[label]]))
    if row["insurance_cents"]:
        out.append(("insurance", row["insurance_cents"]))
    if row["admin_fee_cents"]:
        out.append(("admin fee", row["admin_fee_cents"]))
    if row["late_fee_cents"]:
        out.append(("late fee", row["late_fee_cents"]))
    return out


def total(row) -> int:
    return sum(cents for _, cents in lines_of(row))


def balance(conn, row) -> int:
    return total(row) - invoices_repo.paid_on(conn, row["id"]) - invoices_repo.written_off(conn, row["id"])


def show(conn, invoice_id: int) -> list[str]:
    row = get(conn, invoice_id)
    lease = leases_repo.get(conn, row["lease_id"])
    lines = [f"invoice {row['id']} | {row['tenant_id']} | {lease['unit_id']} | {row['period']} | due {row['due_on']}"]
    lines += [f"{label} | {fmt(cents)}" for label, cents in lines_of(row)]
    paid = invoices_repo.paid_on(conn, row["id"])
    lines.append(f"total | {fmt(total(row))}")
    lines.append(f"paid | {fmt(paid)}")
    lines.append(f"balance | {fmt(total(row) - paid)}")
    return lines


def listing(conn, tenant_id: str) -> list[str]:
    rows = invoices_repo.for_tenant(conn, tenant_id)
    if not rows:
        return ["no invoices"]
    out = []
    for row in rows:
        lease = leases_repo.get(conn, row["lease_id"])
        out.append(f"{row['id']} | {row['period']} | {lease['unit_id']} | due {row['due_on']} | "
                   f"{fmt(total(row))} | balance {fmt(balance(conn, row))}")
    return out


def open_invoices(conn, tenant_id: str):
    """The tenant's invoices with a balance, oldest due first, ties by invoice number."""
    return [row for row in invoices_repo.for_tenant(conn, tenant_id) if balance(conn, row) > 0]
