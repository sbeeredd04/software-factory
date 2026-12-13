"""Late fees.

`assess-fees --on DAY` charges a late fee on every invoice that, on DAY, still has a balance
and is more than 7 days past its due day (due on the 1st: the fee can be charged from the 9th).
The fee is 15% of the invoice's rent after every deduction on it (the promotion and any
discounts), rounded half up, and at least 15.00.
An invoice is charged at most one late fee. The fee is added to that invoice.
Invoices covered by an active payment plan are not charged (see payment_plans.py); plans are
checked on DAY first, so a plan broken by DAY no longer protects its invoices.
A waived late fee (see waivers.py) is never charged again on that invoice.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt, percent_of
from lockbay.db import invoices_repo
from lockbay.services import audit, invoices, payment_plans, waivers

GRACE_DAYS = 7
FEE_PERCENT = 15
MIN_FEE_CENTS = 1500


def rent_after_deductions(conn, row) -> int:
    """The rent line less the promotion and every discount; added charges are not rent."""
    return sum(cents for label, cents in invoices.lines_of(conn, row)
               if label in ("rent", "promotion") or label.endswith("discount"))


def fee_for(conn, row) -> int:
    base = rent_after_deductions(conn, row)
    return max(MIN_FEE_CENTS, percent_of(base, FEE_PERCENT))


def is_late(row, day) -> bool:
    return dates.days_between(dates.from_iso(row["due_on"]), day) > GRACE_DAYS


def assess(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    count, amount = 0, 0
    payment_plans.check_all(conn, day)
    for row in invoices_repo.all_invoices(conn):
        if invoices_repo.late_fee_of(conn, row["id"]) or payment_plans.shields(conn, row["id"]) or waivers.waived(conn, row["id"]):
            continue
        if not is_late(row, day) or invoices.balance(conn, row) <= 0:
            continue
        fee = fee_for(conn, row)
        invoices_repo.set_late_fee(conn, row["id"], fee, day.isoformat())
        audit.record(conn, day.isoformat(), "late-fee", f"invoice {row['id']} {fmt(fee)}")
        count += 1
        amount += fee
    noun = "late fee" if count == 1 else "late fees"
    return [f"assessed {count} {noun} ({fmt(amount)})"]
