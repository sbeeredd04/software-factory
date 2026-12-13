"""Command line: python3 -m plotshare [--data DIR] bill|waitlist|offer."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from plotshare import store
from plotshare.fees import annual_bill, render
from plotshare.waitlist import offer, ordered


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plotshare")
    parser.add_argument("--data", type=Path, default=Path("data"))
    sub = parser.add_subparsers(dest="command", required=True)
    bill = sub.add_parser("bill", help="print a member's plot bill")
    bill.add_argument("member", type=int)
    bill.add_argument("--season", type=int, required=True)
    bill.add_argument("--paid", type=store.parse_date, default=None, help="DD/MM/YYYY")
    sub.add_parser("waitlist", help="print the waiting list in order")
    offer_cmd = sub.add_parser("offer", help="who is offered a free plot")
    offer_cmd.add_argument("plot")
    return parser


def cmd_bill(args: argparse.Namespace) -> int:
    members = store.load_members(args.data)
    plots = store.load_plots(args.data)
    member = members.get(args.member)
    if member is None:
        raise ValueError(f"no member {args.member}")
    if not member.holds_plot:
        raise ValueError(f"member {args.member} holds no plot")
    bill = annual_bill(plots[member.plot], member, args.season, args.paid)
    print(render(bill, member.name))
    return 0


def cmd_waitlist(args: argparse.Namespace) -> int:
    members = store.load_members(args.data)
    for number, app in enumerate(ordered(store.load_waitlist(args.data)), 1):
        who = members[app.member].name if app.member in members else "unknown"
        raised = ", raised beds" if app.wants_raised else ""
        print(f"{number}. {who} (member {app.member}){raised}")
    return 0


def cmd_offer(args: argparse.Namespace) -> int:
    plots = store.load_plots(args.data)
    if args.plot not in plots:
        raise ValueError(f"no plot {args.plot}")
    members = store.load_members(args.data)
    app = offer(store.load_waitlist(args.data), plots[args.plot], members)
    if app is None:
        print(f"nobody on the waiting list suits plot {args.plot}")
    else:
        print(f"offer plot {args.plot} to {members[app.member].name} (member {app.member})")
    return 0


COMMANDS = {"bill": cmd_bill, "waitlist": cmd_waitlist, "offer": cmd_offer}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except (OSError, ValueError, KeyError) as err:
        print(f"plotshare: {err}", file=sys.stderr)
        return 2
