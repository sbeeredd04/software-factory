"""Command line: parse arguments, run one command, save the data file on success."""
import argparse
import sys
from collections.abc import Callable
from typing import Any

from warrantly import (escalation, extensions, models, parts, quota, reports, statement, store,
                       tickets, units)
from warrantly.dates import parse_day
from warrantly.errors import WarrantlyError

Handler = Callable[[dict[str, Any], argparse.Namespace], tuple[list[str], bool]]


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        raise WarrantlyError(message)


def _add(sub: Any, name: str, *args: str, on: bool = False) -> argparse.ArgumentParser:
    cmd = sub.add_parser(name)
    for arg in args:
        cmd.add_argument(arg)
    if on:
        cmd.add_argument("--on", default=None)
    return cmd


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="warrantly")
    parser.add_argument("--db", default="warrantly.json")
    sub = parser.add_subparsers(dest="cmd", parser_class=_Parser)
    _add(sub, "add-model", "model", "name").add_argument("--months", default="12")
    _add(sub, "models")
    _add(sub, "sell", "serial", "model", "customer", on=True).add_argument("--region", default=None)
    _add(sub, "coverage", "serial", on=True)
    _add(sub, "open", "serial", on=True)
    _add(sub, "move", "ticket", "status", on=True)
    _add(sub, "add-part", "part", "price")
    _add(sub, "use", "ticket", "part").add_argument("--qty", default="1")
    _add(sub, "tickets").add_argument("--status", default=None)
    _add(sub, "quota", "serial")
    _add(sub, "escalations", on=True)
    _add(sub, "customer", "customer", on=True)
    _add(sub, "extend", "serial", "months", on=True)
    _add(sub, "regions", on=True)
    _add(sub, "statement", "customer").add_argument("--month", required=True)
    return parser


def _day(args: argparse.Namespace):
    return parse_day(args.on)


HANDLERS: dict[str, Handler] = {
    "add-model": lambda d, a: ([models.add_model(d, a.model, a.name, a.months)], True),
    "models": lambda d, a: (models.list_models(d), False),
    "sell": lambda d, a: ([units.sell(d, a.serial, a.model, a.customer, _day(a), a.region)], True),
    "coverage": lambda d, a: ([units.coverage(d, a.serial, _day(a))], False),
    "open": lambda d, a: ([tickets.open_ticket(d, a.serial, _day(a))], True),
    "move": lambda d, a: ([tickets.move(d, a.ticket, a.status, _day(a))], True),
    "add-part": lambda d, a: ([parts.add_part(d, a.part, a.price)], True),
    "use": lambda d, a: ([parts.use_part(d, a.ticket, a.part, a.qty)], True),
    "tickets": lambda d, a: (tickets.list_tickets(d, a.status), False),
    "quota": lambda d, a: ([quota.free_left(d, a.serial)], False),
    "escalations": lambda d, a: (escalation.escalations(d, _day(a)), False),
    "customer": lambda d, a: (reports.customer(d, a.customer, _day(a)), False),
    "statement": lambda d, a: (statement.statement(d, a.customer, a.month), False),
    "regions": lambda d, a: (reports.regions(d, _day(a)), False),
    "extend": lambda d, a: ([extensions.extend(d, a.serial, a.months, _day(a))], True),
}


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
        if args.cmd is None:
            raise WarrantlyError("a command is needed")
        data = store.load(args.db)
        lines, changed = HANDLERS[args.cmd](data, args)
        if changed:
            store.save(args.db, data)
    except WarrantlyError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    for line in lines:
        print(line)
    return 0
