"""Notice to vacate commands: give-notice, notices."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import vacate_notices


def _give(conn, args):
    return vacate_notices.give(conn, args.lease, day_of(args.on))


def _list(conn, args):
    return vacate_notices.listing(conn, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "give-notice", _give, "record a tenant's notice to vacate")
    p.add_argument("lease", type=int)
    add_day(p)
    p = command(sub, "notices", _list, "leases with a planned move-out on or after a day")
    add_day(p)
