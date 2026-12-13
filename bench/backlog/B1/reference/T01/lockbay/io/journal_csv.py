"""The month's journal as CSV for the accounting package: day, reference, account, account
name, debit, credit; one row per journal line, in journal order (see journal.py)."""
from __future__ import annotations

import csv
import io

from lockbay.core.money import fmt
from lockbay.services import journal

COLUMNS = ("day", "ref", "account", "name", "debit", "credit")


def export(conn, month: str) -> list[str]:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for day, ref, parts in journal.entries(conn, month):
        for account, debit, credit in parts:
            writer.writerow([day, ref, account, journal.ACCOUNTS[account], fmt(debit), fmt(credit)])
    return buffer.getvalue().splitlines()
