"""The monthly billing run.

`bill --month YYYY-MM` creates one invoice per lease that started before the 1st of that month
and had not ended before it, unless the lease already has an invoice for the month (the run
can be repeated safely). The invoice is issued and due on the 1st. It charges the rate in
effect on the 1st (see rates.py) and the monthly price of the lease's protection plan.
The move-in month is covered by the move-in invoice, so it is never billed again.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, leases_repo
from lockbay.services import audit, autopay, insurance, invoices, military, rates


def monthly_amounts(conn, lease, first_day: str) -> dict[str, int]:
    rent = rates.rate_on(conn, lease, first_day)
    plan_price = insurance.monthly_price(lease["insurance_plan"])
    military_part = military.discount_for(conn, lease["tenant_id"], rent)
    others = rent + plan_price - sum(military_part.values())
    return {
        "rent_cents": rent,
        "insurance_cents": plan_price,
        "discounts": {**autopay.discount_for(conn, lease["tenant_id"], others), **military_part},
    }


def amounts_total(amounts: dict) -> int:
    """What an invoice with these amounts charges in all."""
    return amounts["rent_cents"] + amounts["insurance_cents"] - sum(amounts.get("discounts", {}).values())


def bill_month(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon).isoformat()
    period = f"{year:04d}-{mon:02d}"
    created, amount = 0, 0
    for lease in leases_repo.billable_for(conn, first):
        if invoices_repo.for_lease_period(conn, lease["id"], period) is not None:
            continue
        invoice_id = invoices.create(conn, lease=lease, period=period, kind="monthly", issued_on=first,
                                     due_on=first, **monthly_amounts(conn, lease, first))
        amount += invoices.total(conn, invoices.get(conn, invoice_id))
        created += 1
    if created:
        audit.record(conn, first, "bill", f"{period} {created} invoices {fmt(amount)}")
    noun = "invoice" if created == 1 else "invoices"
    return [f"billed {created} {noun} for {period} ({fmt(amount)})"]
