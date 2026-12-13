"""Command line: python3 -m kilnlog [--data DIR] schedule|book|cancel|fee."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

from kilnlog import store
from kilnlog.bookings import book, cancel_booking
from kilnlog.fees import booking_fee
from kilnlog.money import money

TIME = "%Y-%m-%d %H:%M"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kilnlog")
    parser.add_argument("--data", type=Path, default=Path("data"))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("schedule", help="list firings with start and end times")
    book_cmd = sub.add_parser("book", help="book half-shelves in a firing")
    book_cmd.add_argument("firing")
    book_cmd.add_argument("member")
    book_cmd.add_argument("half_shelves", type=int)
    cancel = sub.add_parser("cancel", help="cancel a booking")
    cancel.add_argument("booking")
    cancel.add_argument("--now", type=datetime.fromisoformat, default=None)
    fee = sub.add_parser("fee", help="price of half-shelves in a firing")
    fee.add_argument("firing")
    fee.add_argument("half_shelves", type=int)
    return parser


def cmd_schedule(args: argparse.Namespace) -> int:
    for f in store.load_firings(args.data).values():
        print(f"{f.id:<6}{f.kiln:<7}{f.kind:<8}cone {f.cone:<5}{f.start:{TIME}} -> {f.end:{TIME}}")
    return 0


def cmd_book(args: argparse.Namespace) -> int:
    firings = store.load_firings(args.data)
    bookings = store.load_bookings(args.data)
    booking = book(bookings, firings[args.firing], args.member, args.half_shelves)
    store.save_bookings(args.data, bookings)
    print(f"booked {booking.id}: {booking.half_shelves} half-shelves, fee {money(booking.fee_cents)}")
    return 0


def cmd_cancel(args: argparse.Namespace) -> int:
    firings = store.load_firings(args.data)
    bookings = store.load_bookings(args.data)
    refund = cancel_booking(bookings, firings, args.booking, args.now or datetime.now())
    store.save_bookings(args.data, bookings)
    print(f"cancelled {args.booking}: refund {money(refund)}")
    return 0


def cmd_fee(args: argparse.Namespace) -> int:
    print(money(booking_fee(store.load_firings(args.data)[args.firing], args.half_shelves)))
    return 0


COMMANDS = {"schedule": cmd_schedule, "book": cmd_book, "cancel": cmd_cancel, "fee": cmd_fee}


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except (OSError, ValueError, KeyError, NotImplementedError) as err:
        print(f"kilnlog: {err}", file=sys.stderr)
        return 2
