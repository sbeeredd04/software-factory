"""Hold commands: hold, release, holds."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import holds


def _hold(conn, args):
    return holds.place(conn, args.unit, args.tenant, day_of(args.on))


def _release(conn, args):
    return holds.release(conn, args.unit, day_of(args.on))


def _holds(conn, args):
    return holds.listing(conn, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "hold", _hold, "hold an available unit for a tenant")
    p.add_argument("unit")
    p.add_argument("tenant")
    add_day(p)
    p = command(sub, "release", _release, "release the hold on a unit")
    p.add_argument("unit")
    add_day(p)
    p = command(sub, "holds", _holds, "holds in force on a day")
    add_day(p)
