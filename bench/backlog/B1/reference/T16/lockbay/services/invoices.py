"""Invoices: creating them, their lines and the per-tenant invoice list.

An invoice belongs to one lease and one month (its period). Its charges are an ordered list of
lines (see invoices_repo.py). A new invoice gets no line with a zero amount, except rent. A
promotion is a negative line. `add-charge` appends any other charge to the end of an invoice;
the labels of the built-in lines are reserved for them.

Discounts: each is a negative line worked out from the rent line alone (before the promotion or
any other discount), rounded down to the cent. Discount lines come right after the promotion
(or after rent when there is none), ordered by label.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, NotFound
from lockbay.core.money import fmt, parse_amount
from lockbay.db import invoices_repo, leases_repo
from lockbay.services import audit, credit


def create(conn, *, lease, period: str, kind: str, issued_on: str, due_on: str, rent_cents: int,
           promo_cents: int = 0, insurance_cents: int = 0, admin_fee_cents: int = 0,
           discounts: dict[str, int] | None = None) -> int:
    """Insert an invoice with its lines and apply the tenant's credit to it."""
    invoice_id = invoices_repo.insert(
        conn, lease_id=lease["id"], tenant_id=lease["tenant_id"], period=period, kind=kind,
        issued_on=issued_on, due_on=due_on,
        lines=first_lines(rent_cents, promo_cents, insurance_cents, admin_fee_cents, discounts or {}))
    credit.apply_to_invoice(conn, lease["tenant_id"], invoice_id, issued_on)
    return invoice_id


def first_lines(rent_cents: int, promo_cents: int, insurance_cents: int, admin_fee_cents: int,
                discounts: dict[str, int]) -> list[tuple[str, int]]:
    """The lines of a new invoice in display order; zero amounts are left out, except rent."""
    out = [("rent", rent_cents)]
    if promo_cents:
        out.append(("promotion", -promo_cents))
    out += [(label, -discounts[label]) for label in sorted(discounts) if discounts[label]]
    if insurance_cents:
        out.append(("insurance", insurance_cents))
    if admin_fee_cents:
        out.append(("admin fee", admin_fee_cents))
    return out


RESERVED_LABELS = ("rent", "promotion", "insurance", "admin fee", "late fee")


def add_charge(conn, invoice_id: int, label: str, amount: str, day_text: str) -> list[str]:
    row = get(conn, invoice_id)
    name = (label or "").strip()
    if not name:
        raise BadInput("a charge needs a label")
    if name.lower() in RESERVED_LABELS or name.lower().endswith("discount"):
        raise BadInput(f"the label {name!r} is reserved")
    cents = parse_amount(amount)
    if cents <= 0:
        raise BadInput(f"a charge must be above zero: {amount!r}")
    day = dates.parse_day(day_text).isoformat()
    invoices_repo.add_line(conn, row["id"], name, cents)
    audit.record(conn, day, "add-charge", f"invoice {row['id']} {name} {fmt(cents)}")
    return [f"invoice {row['id']}: {name} {fmt(cents)} added"]


def get(conn, invoice_id: int):
    row = invoices_repo.get(conn, invoice_id)
    if row is None:
        raise NotFound(f"no invoice {invoice_id}")
    return row


def lines_of(conn, row) -> list[tuple[str, int]]:
    """(label, cents) for each line of the invoice, in display order."""
    return invoices_repo.lines(conn, row["id"])


def total(conn, row) -> int:
    return invoices_repo.total_of(conn, row)


def balance(conn, row) -> int:
    return total(conn, row) - invoices_repo.paid_on(conn, row["id"]) - invoices_repo.written_off(conn, row["id"])


def show(conn, invoice_id: int) -> list[str]:
    row = get(conn, invoice_id)
    lease = leases_repo.get(conn, row["lease_id"])
    lines = [f"invoice {row['id']} | {row['tenant_id']} | {lease['unit_id']} | {row['period']} | due {row['due_on']}"]
    lines += [f"{label} | {fmt(cents)}" for label, cents in lines_of(conn, row)]
    paid = invoices_repo.paid_on(conn, row["id"])
    lines.append(f"total | {fmt(total(conn, row))}")
    lines.append(f"paid | {fmt(paid)}")
    lines.append(f"balance | {fmt(total(conn, row) - paid)}")
    return lines


def listing(conn, tenant_id: str) -> list[str]:
    rows = invoices_repo.for_tenant(conn, tenant_id)
    if not rows:
        return ["no invoices"]
    out = []
    for row in rows:
        lease = leases_repo.get(conn, row["lease_id"])
        out.append(f"{row['id']} | {row['period']} | {lease['unit_id']} | due {row['due_on']} | "
                   f"{fmt(total(conn, row))} | balance {fmt(balance(conn, row))}")
    return out


def open_invoices(conn, tenant_id: str):
    """The tenant's invoices with a balance, oldest due first, ties by invoice number."""
    return [row for row in invoices_repo.for_tenant(conn, tenant_id) if balance(conn, row) > 0]
