"""The nightly run, scheduled by the facility for the end of each day.

On the 1st of a month it first bills that month. Every night it then charges late fees and
writes the collection letters that are due, and finally stores the day's occupancy snapshot
(see snapshots.py). Its output is the output of each step, in order.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.services import billing, late_fees, letters, snapshots


def run(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text)
    lines = []
    if day.day == 1:
        lines += billing.bill_month(conn, dates.month_key(day))
    lines += late_fees.assess(conn, day.isoformat())
    lines += letters.send(conn, day.isoformat())
    lines += snapshots.take(conn, day.isoformat())
    return lines
