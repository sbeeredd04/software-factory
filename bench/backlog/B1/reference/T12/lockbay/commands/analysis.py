"""Analysis commands: payment mix, anniversaries, size demand, cohorts, top balances, turnover."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.reports import anniversaries, cohorts, payment_mix, size_demand, top_balances, turnover


def _payment_mix(conn, args):
    return payment_mix.report(conn, args.month)


def _anniversaries(conn, args):
    return anniversaries.report(conn, args.month)


def _size_demand(conn, args):
    return size_demand.report(conn)


def _cohorts(conn, args):
    return cohorts.report(conn, args.year, day_of(args.on))


def _top_balances(conn, args):
    return top_balances.report(conn, day_of(args.on), args.limit)


def _turnover(conn, args):
    return turnover.report(conn, args.year)


def register(sub) -> None:
    p = command(sub, "payment-mix", _payment_mix, "payments of a month by method")
    p.add_argument("--month", required=True)
    p = command(sub, "anniversaries", _anniversaries, "open leases that started in this calendar month of an earlier year")
    p.add_argument("--month", required=True)
    command(sub, "size-demand", _size_demand, "available units against waitlist demand by size class")
    p = command(sub, "cohorts", _cohorts, "move-ins of a year by month and how many stayed")
    p.add_argument("--year", required=True)
    add_day(p)
    p = command(sub, "top-balances", _top_balances, "the tenants who owe the most")
    add_day(p)
    p.add_argument("--limit", default=None)
    p = command(sub, "turnover", _turnover, "move-outs and move-ins per unit in a year")
    p.add_argument("--year", required=True)
