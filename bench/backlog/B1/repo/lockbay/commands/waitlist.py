"""Waitlist commands: waitlist-add, waitlist-remove, waitlist."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import waitlist


def _add(conn, args):
    return waitlist.add(conn, args.tenant, args.size, day_of(args.on))


def _remove(conn, args):
    return waitlist.remove(conn, args.tenant, args.size, day_of(args.on))


def _list(conn, args):
    return waitlist.listing(conn, args.size)


def register(sub) -> None:
    p = command(sub, "waitlist-add", _add, "put a tenant on a size class waitlist")
    p.add_argument("tenant")
    p.add_argument("size")
    add_day(p)
    p = command(sub, "waitlist-remove", _remove, "take a tenant off a waitlist")
    p.add_argument("tenant")
    p.add_argument("size")
    add_day(p)
    p = command(sub, "waitlist", _list, "show waitlists")
    p.add_argument("size", nargs="?")
