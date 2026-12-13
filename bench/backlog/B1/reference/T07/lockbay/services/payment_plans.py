"""Payment plans for tenants who are behind.

`payment-plan TENANT --installments N --on DAY` puts every invoice of the tenant that has a balance on
DAY under one plan. The plan amount is the sum of those balances; it is paid in N monthly
installments (2 to 6), the first due on DAY and each next one a month later. Installments are
equal; the cents that do not divide go into the first one. A tenant has at most one active
plan, and a plan needs a balance to cover.

While a plan is active, no late fee is charged on the invoices it covers (see late_fees.py).
A plan is checked by `payment-plans --on DAY`, and before late fees are assessed:
- it is kept (status "kept") once every covered invoice is paid;
- it is broken (status "broken") when, more than 5 days after an installment's due day,
  less than the installments due so far has been paid on the covered invoices.
After a plan is broken, its invoices are charged late fees again as usual.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.core.money import fmt
from lockbay.db import payments_repo, plans_repo
from lockbay.services import audit, invoices, tenants

MIN_INSTALLMENTS = 2
MAX_INSTALLMENTS = 6
GRACE_DAYS = 5


def get(conn, plan_id: int):
    row = plans_repo.get(conn, plan_id)
    if row is None:
        raise NotFound(f"no payment plan {plan_id}")
    return row


def installment_amounts(amount: int, count: int) -> list[int]:
    base, extra = divmod(amount, count)
    return [base + extra] + [base] * (count - 1)


def schedule(row) -> list[tuple[str, int]]:
    """(due day, amount) of each installment of a plan."""
    start = dates.from_iso(row["made_on"])
    amounts = installment_amounts(row["amount_cents"], row["installments"])
    return [(dates.add_months(start, k).isoformat(), cents) for k, cents in enumerate(amounts)]


def make(conn, tenant_id: str, count_text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    day = dates.parse_day(day_text).isoformat()
    try:
        count = int(count_text)
    except ValueError:
        raise BadInput(f"installments must be a whole number: {count_text!r}") from None
    if not MIN_INSTALLMENTS <= count <= MAX_INSTALLMENTS:
        raise BadInput(f"installments must be {MIN_INSTALLMENTS} to {MAX_INSTALLMENTS}")
    if plans_repo.active_for_tenant(conn, tenant["id"]) is not None:
        raise Refused(f"{tenant['id']} already has an active payment plan")
    open_rows = invoices.open_invoices(conn, tenant["id"])
    amount = sum(invoices.balance(conn, row) for row in open_rows)
    if amount <= 0:
        raise Refused(f"{tenant['id']} owes nothing")
    plan_id = plans_repo.insert(conn, tenant["id"], day, amount, count)
    for row in open_rows:
        plans_repo.cover(conn, plan_id, row["id"])
    audit.record(conn, day, "payment-plan", f"{tenant['id']} {fmt(amount)} in {count}")
    lines = [f"plan {plan_id}: {fmt(amount)} in {count} installments"]
    lines += [f"{due} | {fmt(cents)}" for due, cents in schedule(plans_repo.get(conn, plan_id))]
    return lines


def paid_on_plan(conn, plan_id: int, day: str) -> int:
    total = 0
    for invoice_id in plans_repo.covered(conn, plan_id):
        for row in payments_repo.allocations_for_invoice(conn, invoice_id):
            if row["applied_on"] <= day:
                total += row["amount_cents"]
    return total


def due_by(row, day) -> int:
    """What the plan expects to be paid once the grace after each due day has passed."""
    expected = 0
    for due, cents in schedule(row):
        if dates.days_between(dates.from_iso(due), day) > GRACE_DAYS:
            expected += cents
    return expected


def check(conn, row, day) -> str:
    """Update one active plan as of day; returns its status."""
    if row["status"] != "active":
        return row["status"]
    rows = [invoices.get(conn, invoice_id) for invoice_id in plans_repo.covered(conn, row["id"])]
    if all(invoices.balance(conn, inv) <= 0 for inv in rows):
        plans_repo.close(conn, row["id"], "kept", day.isoformat())
        audit.record(conn, day.isoformat(), "plan-kept", f"plan {row['id']}")
        return "kept"
    paid = paid_on_plan(conn, row["id"], day.isoformat())
    if paid < due_by(row, day):
        plans_repo.close(conn, row["id"], "broken", day.isoformat())
        audit.record(conn, day.isoformat(), "plan-broken", f"plan {row['id']}")
        return "broken"
    return "active"


def check_all(conn, day) -> None:
    for row in plans_repo.listing(conn, "active"):
        check(conn, row, day)


def shields(conn, invoice_id: int) -> bool:
    """True when an active plan covers the invoice (no late fee then)."""
    return plans_repo.active_for_invoice(conn, invoice_id) is not None


def listing(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    check_all(conn, day)
    rows = plans_repo.listing(conn)
    if not rows:
        return ["no payment plans"]
    lines = []
    for row in rows:
        paid = paid_on_plan(conn, row["id"], day.isoformat())
        lines.append(f"{row['id']} | {row['tenant_id']} | {fmt(row['amount_cents'])} | {row['installments']} | "
                     f"paid {fmt(paid)} | {row['status']}")
    return lines


def show(conn, plan_id: int, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    row = get(conn, plan_id)
    status = check(conn, row, day)
    lines = [f"plan {row['id']} | {row['tenant_id']} | {status}"]
    lines += [f"{due} | {fmt(cents)}" for due, cents in schedule(row)]
    lines.append(f"paid {fmt(paid_on_plan(conn, row['id'], day.isoformat()))}")
    lines.append("covers " + ", ".join(str(i) for i in plans_repo.covered(conn, row["id"])))
    return lines
