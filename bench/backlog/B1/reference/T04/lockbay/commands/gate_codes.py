"""Gate code commands: gate-code, revoke-code."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import gate_codes


def _issue(conn, args):
    return gate_codes.issue(conn, args.tenant, args.label, day_of(args.on))


def _revoke(conn, args):
    return gate_codes.revoke(conn, args.code, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "gate-code", _issue, "give a tenant another gate code")
    p.add_argument("tenant")
    p.add_argument("--label", required=True)
    add_day(p)
    p = command(sub, "revoke-code", _revoke, "revoke a tenant gate code")
    p.add_argument("code")
    add_day(p)
