"""Accounting journal for the bookkeeper.

Every invoice and payment of a month becomes a balanced journal entry over these accounts:

    1000 cash             1200 receivables        2100 customer credit
    4000 rent income      4050 promotions (debit) 4100 protection plans   4200 fees

An invoice debits receivables with its total and credits each income account with its lines
(negative lines, the promotion and discounts, are debits on 4050; lines of any other label, such
as charges added to an invoice, are fees). A payment debits cash with its amount, credits receivables
with what was allocated to invoices in the same transaction, and credits customer credit with
the rest. Lines with a zero amount are left out. The trial balance sums debits and credits by
account over the month and must balance.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import invoices_repo, payments_repo
from lockbay.db.connection import all_rows

ACCOUNTS = {
    "1000": "cash",
    "1200": "receivables",
    "2100": "customer credit",
    "4000": "rent income",
    "4050": "promotions",
    "4100": "protection plans",
    "4200": "fees",
}
LINE_ACCOUNTS = {"rent": "4000", "insurance": "4100", "admin fee": "4200", "late fee": "4200"}


def invoice_entry(conn, row) -> list[tuple[str, int, int]]:
    """(account, debit, credit) lines for an invoice."""
    from lockbay.services import invoices

    lines = []
    for label, cents in invoices.lines_of(conn, row):
        if cents > 0:
            lines.append((LINE_ACCOUNTS.get(label, "4200"), 0, cents))
        elif cents < 0:
            lines.append(("4050", -cents, 0))
    lines.insert(0, ("1200", invoices.total(conn, row), 0))
    return [line for line in lines if line[1] or line[2]]


def payment_entry(conn, row) -> list[tuple[str, int, int]]:
    allocated = sum(a["amount_cents"] for a in payments_repo.allocations_for_payment(conn, row["id"])
                    if a["applied_on"] == row["received_on"])
    lines = [("1000", row["amount_cents"], 0), ("1200", 0, allocated), ("2100", 0, row["amount_cents"] - allocated)]
    return [line for line in lines if line[1] or line[2]]


def entries(conn, month: str) -> list[tuple[str, str, list]]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    last = dates.last_of_month(first)
    out = []
    for row in invoices_repo.for_period(conn, f"{year:04d}-{mon:02d}"):
        out.append((row["issued_on"], f"invoice {row['id']}", invoice_entry(conn, row)))
    for row in all_rows(conn, "SELECT * FROM payments WHERE received_on BETWEEN ? AND ? ORDER BY received_on, id",
                        (first.isoformat(), last.isoformat())):
        out.append((row["received_on"], f"payment {row['id']}", payment_entry(conn, row)))
    return sorted(out, key=lambda e: (e[0], e[1].split()[0] != "invoice", int(e[1].split()[1])))


def report(conn, month: str) -> list[str]:
    found = entries(conn, month)
    if not found:
        return ["no entries"]
    lines = []
    for day, ref, parts in found:
        for account, debit, credit in parts:
            lines.append(f"{day} | {ref} | {account} {ACCOUNTS[account]} | {fmt(debit)} | {fmt(credit)}")
    return lines


def trial_balance(conn, month: str) -> list[str]:
    sums: dict[str, list[int]] = {}
    for _, _, parts in entries(conn, month):
        for account, debit, credit in parts:
            pair = sums.setdefault(account, [0, 0])
            pair[0] += debit
            pair[1] += credit
    if not sums:
        return ["no entries"]
    lines = [f"{acc} {ACCOUNTS[acc]} | {fmt(d)} | {fmt(c)}" for acc, (d, c) in sorted(sums.items())]
    debit = sum(d for d, _ in sums.values())
    credit = sum(c for _, c in sums.values())
    state = "balanced" if debit == credit else "OUT OF BALANCE"
    lines.append(f"total | {fmt(debit)} | {fmt(credit)} | {state}")
    return lines
