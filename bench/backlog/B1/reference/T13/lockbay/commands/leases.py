"""Lease commands: move-in, move-out, transfer, leases, insurance, plans, raise-rate, rate-history."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import insurance, leases, rates


def _move_in(conn, args):
    return leases.move_in(conn, args.unit, args.tenant, day_of(args.on), args.insurance, args.promo)


def _move_out(conn, args):
    return leases.move_out(conn, args.lease, day_of(args.on))


def _transfer(conn, args):
    return leases.transfer(conn, args.lease, args.unit, day_of(args.on))


def _list(conn, args):
    return leases.listing(conn, args.open)


def _insurance(conn, args):
    return insurance.change(conn, args.lease, args.plan, day_of(args.on))


def _plans(conn, args):
    return insurance.listing()


def _raise(conn, args):
    return rates.raise_rate(conn, args.lease, args.rate, day_of(args.notice))


def _history(conn, args):
    return rates.history(conn, args.lease)


def register(sub) -> None:
    p = command(sub, "move-in", _move_in, "start a lease: UNIT TENANT")
    p.add_argument("unit")
    p.add_argument("tenant")
    p.add_argument("--insurance")
    p.add_argument("--promo")
    add_day(p)
    p = command(sub, "move-out", _move_out, "end a lease")
    p.add_argument("lease", type=int)
    add_day(p)
    p = command(sub, "transfer", _transfer, "move an open lease's tenant to another unit")
    p.add_argument("lease", type=int)
    p.add_argument("unit")
    add_day(p)
    p = command(sub, "leases", _list, "list leases")
    p.add_argument("--open", action="store_true")
    p = command(sub, "insurance", _insurance, "change a lease's protection plan (or none)")
    p.add_argument("lease", type=int)
    p.add_argument("plan")
    add_day(p)
    command(sub, "plans", _plans, "list protection plans")
    p = command(sub, "raise-rate", _raise, "announce a rent increase for a lease")
    p.add_argument("lease", type=int)
    p.add_argument("rate")
    add_day(p, "--notice", "the notice day (default: today)")
    p = command(sub, "rate-history", _history, "rates of a lease over time")
    p.add_argument("lease", type=int)
