"""Promises to pay, taken on collection calls.

`promise TENANT AMOUNT --by DAY --on DAY` records that the tenant promised to pay AMOUNT by
the given day (at most 14 days after the call, and not before it). The tenant must owe money.
A promise is kept when the tenant's payments received from the call day up to and including
the promised day add up to at least the amount; it is broken once that day has passed without
that; until then it is pending. A tenant can hold one pending promise at a time.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.core.money import fmt, parse_amount
from lockbay.db.connection import all_rows, scalar
from lockbay.services import audit, invoices, tenants

MAX_DAYS = 14


def received(conn, tenant_id: str, first: str, last: str) -> int:
    return scalar(conn, "SELECT SUM(amount_cents) FROM payments WHERE tenant_id = ? AND received_on BETWEEN ? AND ?",
                  (tenant_id, first, last), 0)


def status(conn, row, day: str) -> str:
    paid = received(conn, row["tenant_id"], row["made_on"], min(row["pay_by"], day))
    if paid >= row["amount_cents"]:
        return "kept"
    return "broken" if day > row["pay_by"] else "pending"


def make(conn, tenant_id: str, amount_text: str, by_text: str, day_text: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    amount = parse_amount(amount_text)
    day = dates.parse_day(day_text)
    pay_by = dates.parse_day(by_text)
    if pay_by < day:
        raise BadInput("the promised day is before the call")
    if dates.days_between(day, pay_by) > MAX_DAYS:
        raise Refused(f"a promise can be at most {MAX_DAYS} days out")
    owed = sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant["id"]))
    if owed <= 0:
        raise Refused(f"{tenant['id']} owes nothing")
    for row in all_rows(conn, "SELECT * FROM promises WHERE tenant_id = ?", (tenant["id"],)):
        if status(conn, row, day.isoformat()) == "pending":
            raise Refused(f"{tenant['id']} already promised {fmt(row['amount_cents'])} by {row['pay_by']}")
    cur = conn.execute("INSERT INTO promises (tenant_id, made_on, pay_by, amount_cents) VALUES (?, ?, ?, ?)",
                       (tenant["id"], day.isoformat(), pay_by.isoformat(), amount))
    audit.record(conn, day.isoformat(), "promise", f"{tenant['id']} {fmt(amount)} by {pay_by.isoformat()}")
    return [f"promise {cur.lastrowid}: {tenant['id']} pays {fmt(amount)} by {pay_by.isoformat()}"]


def listing(conn, day_text: str, only: str | None) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    lines = []
    for row in all_rows(conn, "SELECT * FROM promises ORDER BY pay_by, id"):
        state = status(conn, row, day)
        if only and state != only:
            continue
        lines.append(f"{row['id']} | {row['tenant_id']} | {fmt(row['amount_cents'])} | by {row['pay_by']} | {state}")
    return lines or ["no promises"]
