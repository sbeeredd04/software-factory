"""Autopay commands: autopay, autopay-off, autopay-run, autopay-failed."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import autopay


def _on(conn, args):
    return autopay.sign_up(conn, args.tenant, args.card, day_of(args.on))


def _off(conn, args):
    return autopay.stop(conn, args.tenant, day_of(args.on))


def _failed(conn, args):
    return autopay.failed(conn, args.tenant, day_of(args.on))


def _run(conn, args):
    return autopay.run(conn, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "autopay", _on, "put a tenant on autopay with a card")
    p.add_argument("tenant")
    p.add_argument("--card", required=True)
    add_day(p)
    p = command(sub, "autopay-off", _off, "take a tenant off autopay")
    p.add_argument("tenant")
    add_day(p)
    p = command(sub, "autopay-run", _run, "charge what autopay tenants owe")
    add_day(p)
    p = command(sub, "autopay-failed", _failed, "record a failed autopay card charge")
    p.add_argument("tenant")
    add_day(p)
