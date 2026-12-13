"""Charge commands: add-charge."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import invoices


def _add(conn, args):
    return invoices.add_charge(conn, args.invoice, args.label, args.amount, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "add-charge", _add, "add a charge to an invoice: INVOICE LABEL AMOUNT")
    p.add_argument("invoice", type=int)
    p.add_argument("label")
    p.add_argument("amount")
    add_day(p)
