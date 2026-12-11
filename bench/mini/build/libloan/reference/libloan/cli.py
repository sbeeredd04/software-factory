"""The libloan command line: parse arguments, run one command, save on success."""
import argparse
import sys
from datetime import date

from libloan import catalog, fees, holds, loans, members, payments, reports, returns, store
from libloan.errors import LibraryError


def _day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a day: {text}") from None


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="libloan")
    parser.add_argument("--db", default="library.json")
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("add-book")
    add.add_argument("isbn")
    add.add_argument("title")
    add.add_argument("--copies", type=int, default=1)
    member = sub.add_parser("add-member")
    member.add_argument("member")
    member.add_argument("name")
    sub.add_parser("members")
    sub.add_parser("books")
    for name in ("borrow", "return", "hold"):
        cmd = sub.add_parser(name)
        cmd.add_argument("member")
        cmd.add_argument("isbn")
        if name != "hold":
            cmd.add_argument("--on", type=_day, default=None)
    sub.add_parser("balance").add_argument("member")
    pay = sub.add_parser("pay")
    pay.add_argument("member")
    pay.add_argument("amount")
    sub.add_parser("overdue").add_argument("--on", type=_day, default=None)
    return parser


COMMANDS = {
    "add-book": (True, lambda d, a: catalog.add_book(d, a.isbn, a.title, a.copies)),
    "add-member": (True, lambda d, a: members.add_member(d, a.member, a.name)),
    "members": (False, lambda d, a: members.list_members(d)),
    "books": (False, lambda d, a: catalog.list_books(d)),
    "borrow": (True, lambda d, a: loans.borrow(d, a.member, a.isbn, a.on)),
    "return": (True, lambda d, a: returns.return_book(d, a.member, a.isbn, a.on)),
    "hold": (True, lambda d, a: holds.place_hold(d, a.member, a.isbn)),
    "balance": (False, lambda d, a: fees.balance(d, a.member)),
    "pay": (True, lambda d, a: payments.pay(d, a.member, a.amount)),
    "overdue": (False, lambda d, a: reports.overdue(d, a.on)),
}


def main(argv: list[str] | None = None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    if getattr(args, "on", "absent") is None:
        args.on = date.today()
    data = store.load(args.db)
    writes, handler = COMMANDS[args.command]
    try:
        output = handler(data, args)
    except LibraryError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return exc.code
    if writes:
        store.save(args.db, data)
    print(output)
    return 0
