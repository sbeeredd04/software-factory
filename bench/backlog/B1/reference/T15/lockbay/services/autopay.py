"""Autopay: tenants whose invoices are charged to a card on file.

`autopay TENANT --card LAST4` signs a tenant up (again: replaces the card). The billing run
gives a tenant on autopay a flat "autopay discount" of 3.00 on each monthly invoice, never more
than the invoice's other lines add up to; move-in invoices get none. `autopay-run --on DAY` charges, in tenant id order, what each
tenant on autopay owes on invoices due on or before DAY, as one card payment applied like a
payment taken at the desk.

`autopay-failed TENANT --on DAY` records that the card charge failed. At MAX_FAILURES failures
in a row the tenant is taken off autopay with a note; a successful autopay charge resets the count.
"""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.errors import BadInput, Refused
from lockbay.core.money import fmt
from lockbay.db import notes_repo, payments_repo
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, invoices, payments, tenants

DISCOUNT_CENTS = 300
LABEL = "autopay discount"
MAX_FAILURES = 2


def enrolment(conn, tenant_id: str):
    return one(conn, "SELECT * FROM autopay WHERE tenant_id = ?", (tenant_id,))


def discount_for(conn, tenant_id: str, other_lines_cents: int) -> dict[str, int]:
    """The discount on a monthly invoice whose other lines add up to other_lines_cents."""
    if enrolment(conn, tenant_id) is None:
        return {}
    return {LABEL: max(0, min(DISCOUNT_CENTS, other_lines_cents))}


def sign_up(conn, tenant_id: str, card: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    last4 = (card or "").strip()
    if len(last4) != 4 or not last4.isdigit():
        raise BadInput(f"bad card ending: {card!r}")
    day = dates.parse_day(day).isoformat()
    conn.execute("INSERT INTO autopay (tenant_id, card_last4, since) VALUES (?, ?, ?)"
                 " ON CONFLICT (tenant_id) DO UPDATE SET card_last4 = excluded.card_last4, failures = 0",
                 (tenant["id"], last4, day))
    audit.record(conn, day, "autopay", f"{tenant['id']} {last4}")
    return [f"autopay on for {tenant['id']} (card ending {last4})"]


def stop(conn, tenant_id: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    if enrolment(conn, tenant["id"]) is None:
        raise Refused(f"{tenant['id']} is not on autopay")
    conn.execute("DELETE FROM autopay WHERE tenant_id = ?", (tenant["id"],))
    audit.record(conn, dates.parse_day(day).isoformat(), "autopay-off", tenant["id"])
    return [f"autopay off for {tenant['id']}"]


def due_by(conn, tenant_id: str, day: str) -> int:
    return sum(invoices.balance(conn, row) for row in invoices.open_invoices(conn, tenant_id) if row["due_on"] <= day)


def run(conn, day: str) -> list[str]:
    day = dates.parse_day(day).isoformat()
    lines, count, amount = [], 0, 0
    for row in all_rows(conn, "SELECT * FROM autopay ORDER BY tenant_id"):
        owed = due_by(conn, row["tenant_id"], day)
        if owed <= 0:
            continue
        payment_id = payments_repo.insert(conn, row["tenant_id"], day, owed, "card")
        payments.allocate(conn, row["tenant_id"], payment_id, owed, day)
        audit.record(conn, day, "payment", f"{row['tenant_id']} {fmt(owed)} card")
        conn.execute("UPDATE autopay SET failures = 0 WHERE tenant_id = ?", (row["tenant_id"],))
        lines.append(f"{row['tenant_id']} | {fmt(owed)}")
        count += 1
        amount += owed
    lines.append(f"autopay: {count} charges ({fmt(amount)})")
    return lines


def failed(conn, tenant_id: str, day: str) -> list[str]:
    tenant = tenants.get(conn, tenant_id)
    row = enrolment(conn, tenant["id"])
    if row is None:
        raise Refused(f"{tenant['id']} is not on autopay")
    day = dates.parse_day(day).isoformat()
    count = row["failures"] + 1
    conn.execute("UPDATE autopay SET failures = ? WHERE tenant_id = ?", (count, tenant["id"]))
    audit.record(conn, day, "autopay-failed", f"{tenant['id']} {count}")
    lines = [f"autopay failure {count} for {tenant['id']}"]
    if count >= MAX_FAILURES:
        lines += stop(conn, tenant["id"], day)
        notes_repo.note_insert(conn, tenant["id"], day, f"autopay removed after {MAX_FAILURES} failed charges")
    return lines


def card_line(conn, tenant_id: str) -> list[str]:
    row = enrolment(conn, tenant_id)
    return [f"autopay card ending {row['card_last4']}"] if row else []
