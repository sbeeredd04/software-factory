"""Report commands: occupancy, rent-roll, aging, revenue, activity."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.reports import (activity, aging, concessions, daily_close, insurance_uptake, occupancy, rent_roll,
                             revenue, stays, unit_mix, vacancy)


def _occupancy(conn, args):
    return occupancy.report(conn)


def _rent_roll(conn, args):
    return rent_roll.report(conn, day_of(args.on))


def _aging(conn, args):
    return aging.report(conn, day_of(args.on))


def _revenue(conn, args):
    return revenue.report(conn, args.month)


def _activity(conn, args):
    return activity.report(conn, args.month)


def _unit_mix(conn, args):
    return unit_mix.report(conn)


def _stays(conn, args):
    return stays.report(conn, day_of(args.on))


def _concessions(conn, args):
    return concessions.report(conn, args.month)


def _uptake(conn, args):
    return insurance_uptake.report(conn)


def _vacancy(conn, args):
    return vacancy.report(conn, day_of(args.on))


def _close(conn, args):
    return daily_close.report(conn, day_of(args.on))


def register(sub) -> None:
    command(sub, "unit-mix", _unit_mix, "units by size class and climate")
    p = command(sub, "stays", _stays, "length of stay")
    add_day(p)
    p = command(sub, "concessions", _concessions, "promotion discounts given in a month")
    p.add_argument("--month", required=True)
    command(sub, "insurance-uptake", _uptake, "protection plans among open leases")
    p = command(sub, "vacancy", _vacancy, "vacant units and days empty")
    add_day(p)
    p = command(sub, "daily-close", _close, "money taken on a day")
    add_day(p)
    command(sub, "occupancy", _occupancy, "occupied units by size class")
    p = command(sub, "rent-roll", _rent_roll, "active leases and their rates on a day")
    add_day(p)
    p = command(sub, "aging", _aging, "unpaid balances by age")
    add_day(p)
    p = command(sub, "revenue", _revenue, "billed and collected for a month")
    p.add_argument("--month", required=True)
    p = command(sub, "activity", _activity, "move-ins and move-outs of a month")
    p.add_argument("--month", required=True)
