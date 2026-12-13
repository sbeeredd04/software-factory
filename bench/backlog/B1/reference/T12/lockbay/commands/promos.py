"""Promotion commands: add-promo, promos."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import promotions


def _add(conn, args):
    return promotions.add(conn, args.code, args.percent, args.until, day_of(args.on))


def _list(conn, args):
    return promotions.listing(conn)


def register(sub) -> None:
    p = command(sub, "add-promo", _add, "add a move-in promotion: CODE PERCENT")
    p.add_argument("code")
    p.add_argument("percent")
    p.add_argument("--until")
    add_day(p)
    command(sub, "promos", _list, "list promotions")
