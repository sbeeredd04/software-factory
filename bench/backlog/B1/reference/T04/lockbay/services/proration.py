"""The move-in invoice.

A move-in is charged at once for the rest of its month, counting the move-in day:
rent and insurance are each the monthly amount times days left / days in the month, rounded
half up to the cent. A move-in on the 1st pays the full month. The promotion, when one is
used, is its percentage of that (prorated) rent, rounded half up. The one-time admin fee is
20.00. The invoice is due on the move-in day.
"""
from __future__ import annotations

import datetime as dt

from lockbay.core import dates
from lockbay.core.money import percent_of, prorate

ADMIN_FEE_CENTS = 2000


def first_invoice_amounts(start: dt.date, rate_cents: int, insurance_cents: int,
                          promo_percent: int | None) -> dict[str, int]:
    left = dates.remaining_days_in_month(start)
    month_days = dates.days_in_month(start.year, start.month)
    rent = prorate(rate_cents, left, month_days)
    return {
        "rent_cents": rent,
        "promo_cents": percent_of(rent, promo_percent) if promo_percent else 0,
        "insurance_cents": prorate(insurance_cents, left, month_days),
        "admin_fee_cents": ADMIN_FEE_CENTS,
    }
