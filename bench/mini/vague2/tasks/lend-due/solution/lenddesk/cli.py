"""Command line: due, fine and hours."""

import argparse
from datetime import date

from lenddesk.catalog import KINDS
from lenddesk.fines import fine_cents, money
from lenddesk.hours import describe
from lenddesk.loans import due_date
from lenddesk.members import LOAN_LIMITS


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lenddesk")
    sub = parser.add_subparsers(dest="command", required=True)
    d = sub.add_parser("due", help="due date for a checkout")
    d.add_argument("kind", choices=KINDS)
    d.add_argument("out", help="checkout date, YYYY-MM-DD")
    f = sub.add_parser("fine", help="late fine for one item")
    f.add_argument("--due", required=True, help="YYYY-MM-DD")
    f.add_argument("--returned", required=True, help="YYYY-MM-DD")
    f.add_argument("--member", choices=sorted(LOAN_LIMITS), default="adult")
    h = sub.add_parser("hours", help="opening hours on a date")
    h.add_argument("day", help="YYYY-MM-DD")
    return parser


def _cmd_due(args) -> int:
    print(f"due {due_date(args.kind, date.fromisoformat(args.out)):%a %d %b %Y}")
    return 0


def _cmd_fine(args) -> int:
    cents = fine_cents(date.fromisoformat(args.due), date.fromisoformat(args.returned),
                       args.member)
    print(f"fine {money(cents)}")
    return 0


def _cmd_hours(args) -> int:
    print(describe(date.fromisoformat(args.day)))
    return 0


COMMANDS = {"due": _cmd_due, "fine": _cmd_fine, "hours": _cmd_hours}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
