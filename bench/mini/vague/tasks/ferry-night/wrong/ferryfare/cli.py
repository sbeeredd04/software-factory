"""Command line: quote, next and ports."""

import argparse
from datetime import datetime

from ferryfare.fares import quote
from ferryfare.routes import PORTS, check_port
from ferryfare.tickets import format_ticket
from ferryfare.timetable import next_departure


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ferryfare")
    sub = parser.add_subparsers(dest="command", required=True)
    q = sub.add_parser("quote", help="price a trip")
    q.add_argument("origin")
    q.add_argument("dest")
    for kind in ("adult", "child", "senior", "infant"):
        q.add_argument(f"--{kind}", type=int, default=0, help=f"number of {kind} passengers")
    q.add_argument("--return", dest="return_trip", action="store_true")
    q.add_argument("--card", action="store_true", help="islander card holder")
    n = sub.add_parser("next", help="next sailing from a port")
    n.add_argument("origin")
    n.add_argument("--at", help="YYYY-MM-DDTHH:MM, default now")
    sub.add_parser("ports", help="list ports")
    return parser


def _cmd_quote(args) -> int:
    party = (["adult"] * args.adult + ["child"] * args.child
             + ["senior"] * args.senior + ["infant"] * args.infant)
    print(format_ticket(quote(args.origin, args.dest, party,
                              return_trip=args.return_trip, card=args.card)))
    return 0


def _cmd_next(args) -> int:
    origin = check_port(args.origin)
    at = datetime.fromisoformat(args.at) if args.at else datetime.now()
    dep = next_departure(origin, at)
    if dep is None:
        print(f"No sailings from {origin} in the next week.")
        return 1
    stamp = "%H:%M" if dep.depart.date() == at.date() else "%a %d %b %H:%M"
    print(f"{dep.origin} {dep.depart:{stamp}} -> {dep.dest} {dep.arrive:%H:%M}")
    return 0


def _cmd_ports(args) -> int:
    for code, name in PORTS.items():
        print(f"{code}  {name}")
    return 0


COMMANDS = {"quote": _cmd_quote, "next": _cmd_next, "ports": _cmd_ports}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
