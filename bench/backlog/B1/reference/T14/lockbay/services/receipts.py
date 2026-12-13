"""Payment receipts.

`receipt PAYMENT` prints the facility name, the payment (number, day, tenant, method, amount),
one line per invoice it paid, and the part of it still held as credit.
"""
from __future__ import annotations

from lockbay.core.errors import NotFound
from lockbay.core.money import fmt
from lockbay.db import ops_repo, payments_repo
from lockbay.services import facility, invoices


def render(conn, payment_id: int) -> list[str]:
    payment = payments_repo.get(conn, payment_id)
    if payment is None:
        raise NotFound(f"no payment {payment_id}")
    name = ops_repo.setting(conn, "facility_name", facility.DEFAULT_NAME)
    lines = [name, f"receipt for payment {payment['id']}",
             f"{payment['received_on']} | {payment['tenant_id']} | {payment['method']} | "
             f"{fmt(payment['amount_cents'])}"]
    for row in payments_repo.allocations_for_payment(conn, payment_id):
        invoice = invoices.get(conn, row["invoice_id"])
        lines.append(f"invoice {invoice['id']} ({invoice['period']}) | {fmt(row['amount_cents'])}")
    lines.append(f"credit | {fmt(payments_repo.unallocated(conn, payment_id))}")
    return lines
