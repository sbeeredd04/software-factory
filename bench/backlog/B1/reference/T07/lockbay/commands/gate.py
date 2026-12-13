"""Gate commands: gate, gate-log."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import gate


def _check(conn, args):
    return gate.check(conn, args.code, day_of(args.on))


def _log(conn, args):
    return gate.log(conn, args.on)


def register(sub) -> None:
    p = command(sub, "gate", _check, "check a gate code")
    p.add_argument("code")
    add_day(p)
    p = command(sub, "gate-log", _log, "list gate checks")
    add_day(p, help_text="only this day")
