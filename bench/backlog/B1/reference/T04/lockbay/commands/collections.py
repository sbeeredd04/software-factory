"""Collection commands: delinquency, send-letters, letters, auctions."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.reports import delinquency_report
from lockbay.services import auctions, letters


def _delinquency(conn, args):
    return delinquency_report.report(conn, day_of(args.on))


def _send(conn, args):
    return letters.send(conn, day_of(args.on))


def _letters(conn, args):
    return letters.listing(conn, args.tenant)


def _schedule(conn, args):
    return auctions.schedule(conn, args.lease, day_of(args.on))


def _cancel(conn, args):
    return auctions.cancel(conn, args.auction, day_of(args.on))


def _hold(conn, args):
    return auctions.hold(conn, args.auction, args.amount, day_of(args.on))


def _list(conn, args):
    return auctions.listing(conn)


def register(sub) -> None:
    p = command(sub, "delinquency", _delinquency, "tenants who are behind")
    add_day(p)
    p = command(sub, "send-letters", _send, "write the collection letters that are due")
    add_day(p)
    p = command(sub, "letters", _letters, "list letters sent to a tenant")
    p.add_argument("tenant")
    p = command(sub, "schedule-auction", _schedule, "schedule a lien auction for a lease")
    p.add_argument("lease", type=int)
    add_day(p)
    p = command(sub, "cancel-auction", _cancel, "cancel a scheduled auction")
    p.add_argument("auction", type=int)
    add_day(p)
    p = command(sub, "hold-auction", _hold, "record a held auction and its proceeds")
    p.add_argument("auction", type=int)
    p.add_argument("amount")
    add_day(p)
    command(sub, "auctions", _list, "list auctions")
