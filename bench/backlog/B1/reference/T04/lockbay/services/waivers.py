"""Waiving a late fee.

`waive-fee INVOICE --reason TEXT --on DAY` takes the late fee off an invoice (the invoice total
drops by the fee). Only a fee not yet paid can be waived: refused when the invoice has no late
fee, or when what was paid on it already covers more than its total without the fee. An invoice
whose fee was waived is never charged a late fee again. `waivers --month` lists waived fees.
"""
from __future__ import annotations

from lockbay.core import dates, ids
from lockbay.core.errors import Refused
from lockbay.core.money import fmt
from lockbay.db import invoices_repo
from lockbay.db.connection import all_rows, one
from lockbay.services import audit, invoices


def waived(conn, invoice_id: int) -> bool:
    return one(conn, "SELECT 1 FROM fee_waivers WHERE invoice_id = ?", (invoice_id,)) is not None


def waive(conn, invoice_id: int, reason: str, day_text: str) -> list[str]:
    row = invoices.get(conn, invoice_id)
    why = ids.name(reason, "reason")
    day = dates.parse_day(day_text).isoformat()
    fee = row["late_fee_cents"]
    if not fee:
        raise Refused(f"invoice {invoice_id} has no late fee")
    paid = invoices_repo.paid_on(conn, invoice_id)
    if paid > invoices.total(row) - fee:
        raise Refused(f"the late fee of invoice {invoice_id} is already paid")
    conn.execute("UPDATE invoices SET late_fee_cents = 0 WHERE id = ?", (invoice_id,))
    conn.execute("INSERT INTO fee_waivers (invoice_id, day, amount_cents, reason) VALUES (?, ?, ?, ?)",
                 (invoice_id, day, fee, why))
    audit.record(conn, day, "waive-fee", f"invoice {invoice_id} {fmt(fee)}")
    return [f"late fee {fmt(fee)} waived on invoice {invoice_id}"]


def listing(conn, month: str | None) -> list[str]:
    rows = all_rows(conn, "SELECT * FROM fee_waivers ORDER BY day, invoice_id")
    if month:
        year, mon = dates.parse_month(month)
        rows = [row for row in rows if row["day"].startswith(f"{year:04d}-{mon:02d}")]
    if not rows:
        return ["no waivers"]
    lines = [f"{row['day']} | invoice {row['invoice_id']} | {fmt(row['amount_cents'])} | {row['reason']}"
             for row in rows]
    lines.append(f"total | {fmt(sum(row['amount_cents'] for row in rows))}")
    return lines
