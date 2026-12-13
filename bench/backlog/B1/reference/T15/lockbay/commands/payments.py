"""Money commands: pay, payments, balance, statement, refund."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import accounts, payments


def _pay(conn, args):
    return payments.pay(conn, args.tenant, args.amount, day_of(args.on), args.method)


def _payments(conn, args):
    return payments.listing(conn, args.tenant)


def _balance(conn, args):
    return accounts.balance(conn, args.tenant)


def _statement(conn, args):
    return accounts.statement(conn, args.tenant)


def _refund(conn, args):
    return accounts.refund(conn, args.tenant, args.amount, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "pay", _pay, "record a payment")
    p.add_argument("tenant")
    p.add_argument("amount")
    p.add_argument("--method", default=None, help="cash (default), card or check")
    add_day(p)
    p = command(sub, "payments", _payments, "list a tenant's payments")
    p.add_argument("tenant")
    p = command(sub, "balance", _balance, "what a tenant owes")
    p.add_argument("tenant")
    p = command(sub, "statement", _statement, "a tenant's account history")
    p.add_argument("tenant")
    p = command(sub, "refund", _refund, "pay back a tenant's credit")
    p.add_argument("tenant")
    p.add_argument("amount")
    add_day(p)
