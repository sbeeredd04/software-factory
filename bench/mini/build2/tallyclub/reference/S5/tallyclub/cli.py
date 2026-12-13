"""Desk command line: tallyclub --db FILE COMMAND ARGS [--on DAY]."""
import argparse
import sys
from datetime import date
from pathlib import Path

from tallyclub import bookings, courts, ledger, members, refunds, store
from tallyclub import closures
from tallyclub import noshows, reports
from tallyclub.dates import parse_day, parse_hour
from tallyclub.errors import ClubError


def _book(data: dict, args: argparse.Namespace, today: date) -> list[str]:
    day, hour = parse_day(args.day), parse_hour(args.hour)
    return bookings.book(data, args.member, args.court, day, hour, today, args.guest)


# command -> (positional arguments, options with defaults, changes the data file, handler)
COMMANDS = {
    "join": (("member", "name"), {"--tier": "basic"}, True,
             lambda d, a, t: members.join(d, a.member, a.name, a.tier)),
    "members": ((), {}, False, lambda d, a, t: members.listing(d, t)),
    "add-court": (("court",), {}, True, lambda d, a, t: courts.add(d, a.court)),
    "courts": ((), {}, False, lambda d, a, t: courts.listing(d)),
    "topup": (("member", "amount"), {}, True, lambda d, a, t: ledger.topup(d, a.member, a.amount, t)),
    "balance": (("member",), {}, False, lambda d, a, t: ledger.show_balance(d, a.member)),
    "book": (("member", "court", "day", "hour"), {"--guest": None}, True, _book),
    "cancel": (("booking",), {}, True, lambda d, a, t: refunds.cancel(d, a.booking, t)),
    "sheet": (("day",), {}, False, lambda d, a, t: reports.sheet(d, parse_day(a.day))),
    "statement": (("member",), {}, False, lambda d, a, t: ledger.statement(d, a.member)),
    "checkin": (("booking",), {}, True, lambda d, a, t: noshows.checkin(d, a.booking, t)),
    "noshows": (("member",), {}, False, lambda d, a, t: noshows.report(d, a.member, t)),
    "usage": (("first", "last"), {}, False,
              lambda d, a, t: reports.usage(d, parse_day(a.first), parse_day(a.last))),
    "set-tier": (("member", "tier"), {"--season": None}, True,
                 lambda d, a, t: members.set_tier(d, a.member, a.tier, a.season)),
    "close": (("court", "day"), {}, True, lambda d, a, t: closures.close(d, a.court, parse_day(a.day), t)),
    "leaders": (("first", "last"), {}, False,
                lambda d, a, t: reports.leaders(d, parse_day(a.first), parse_day(a.last))),
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tallyclub")
    parser.add_argument("--db", default="tallyclub.json")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, (positionals, options, _changes, _handler) in COMMANDS.items():
        command = sub.add_parser(name)
        for positional in positionals:
            command.add_argument(positional)
        for option, default in options.items():
            command.add_argument(option, default=default)
        command.add_argument("--on")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run one desk command; returns 0 on success, 2 for a refused request or a usage mistake."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return 0 if exc.code == 0 else 2
    _positionals, _options, changes, handler = COMMANDS[args.command]
    path = Path(args.db)
    try:
        today = parse_day(args.on) if args.on else date.today()
        data = store.load(path)
        lines = handler(data, args, today)
        if changes:
            store.save(path, data)
    except ClubError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for line in lines:
        print(line)
    return 0
