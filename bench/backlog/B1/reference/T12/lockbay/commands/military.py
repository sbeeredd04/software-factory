"""Military discount commands: military, military-off."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import military


def _on(conn, args):
    return military.register(conn, args.tenant, day_of(args.on))


def _off(conn, args):
    return military.remove(conn, args.tenant, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "military", _on, "give a tenant the military discount")
    p.add_argument("tenant")
    add_day(p)
    p = command(sub, "military-off", _off, "end a tenant's military discount")
    p.add_argument("tenant")
    add_day(p)
