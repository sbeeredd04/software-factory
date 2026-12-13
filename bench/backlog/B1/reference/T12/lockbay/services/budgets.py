"""Monthly income budgets and how the month did against them.

`budget --month YYYY-MM --account ACCOUNT --amount X` sets the budget of an income account
(4000 rent income, 4100 protection plans, 4200 fees) for a month; setting it again replaces it.
`budget-report --month YYYY-MM` compares, for each budgeted account, the budget with what the
month's journal credited to that account (see journal.py): actual, the difference (actual minus
budget) and actual as a percentage of budget, rounded half up.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput
from lockbay.core.money import fmt, parse_amount
from lockbay.db.connection import all_rows
from lockbay.reports.occupancy import percent
from lockbay.services import audit, journal

INCOME_ACCOUNTS = ("4000", "4100", "4200")


def month_key(text: str) -> str:
    year, mon = dates.parse_month(text)
    return f"{year:04d}-{mon:02d}"


def set_budget(conn, month: str, account: str, amount: str, day: str) -> list[str]:
    key = month_key(month)
    if account not in INCOME_ACCOUNTS:
        raise BadInput(f"account must be one of {', '.join(INCOME_ACCOUNTS)}")
    cents = parse_amount(amount)
    conn.execute("INSERT INTO budgets (month, account, amount_cents) VALUES (?, ?, ?)"
                 " ON CONFLICT(month, account) DO UPDATE SET amount_cents = excluded.amount_cents",
                 (key, account, cents))
    audit.record(conn, day, "budget", f"{key} {account} {fmt(cents)}")
    return [f"budget {key} {account} {journal.ACCOUNTS[account]}: {fmt(cents)}"]


def actuals(conn, month: str) -> dict[str, int]:
    sums: dict[str, int] = {}
    for _, _, parts in journal.entries(conn, month):
        for account, _, credit in parts:
            sums[account] = sums.get(account, 0) + credit
    return sums


def report(conn, month: str) -> list[str]:
    key = month_key(month)
    rows = all_rows(conn, "SELECT * FROM budgets WHERE month = ? ORDER BY account", (key,))
    if not rows:
        return [f"no budget for {key}"]
    actual = actuals(conn, key)
    lines = []
    for row in rows:
        got = actual.get(row["account"], 0)
        diff = got - row["amount_cents"]
        sign = "-" if diff < 0 else ""
        share = percent(got, row["amount_cents"]) if row["amount_cents"] else 0
        lines.append(f"{row['account']} {journal.ACCOUNTS[row['account']]} | {fmt(row['amount_cents'])} | {fmt(got)} | "
                     f"{sign}{fmt(abs(diff))} | {share}%")
    return lines
