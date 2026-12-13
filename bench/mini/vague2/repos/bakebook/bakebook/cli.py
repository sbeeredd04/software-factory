"""Command line: menu, price and open."""

import argparse
from datetime import date

from bakebook.menu import MENU, parse_items
from bakebook.pricing import price
from bakebook.receipts import format_bill, money
from bakebook.shop import is_open


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bakebook")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("menu", help="list the menu")
    p = sub.add_parser("price", help="price an order")
    p.add_argument("items", nargs="+", help="CODE=QTY")
    o = sub.add_parser("open", help="is the shop open for pickups on a date")
    o.add_argument("day", help="YYYY-MM-DD")
    return parser


def _cmd_menu(args) -> int:
    for item in MENU.values():
        print(f"{item.code:<5} {item.name:<20} {money(item.price_cents):>6}")
    return 0


def _cmd_price(args) -> int:
    print(format_bill(price(parse_items(args.items))))
    return 0


def _cmd_open(args) -> int:
    day = date.fromisoformat(args.day)
    print(f"{day:%a %d %b %Y}: {'open' if is_open(day) else 'closed'}")
    return 0


COMMANDS = {"menu": _cmd_menu, "price": _cmd_price, "open": _cmd_open}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        return COMMANDS[args.command](args)
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
