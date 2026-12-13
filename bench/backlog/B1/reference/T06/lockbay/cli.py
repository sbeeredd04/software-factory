"""The command line. `python -m lockbay [--db FILE] COMMAND ...`.

Each command prints its result lines on stdout and exits 0. A failure prints one line,
"error: <message>", on stderr, prints nothing on stdout, changes nothing, and exits with the
error's code: 2 bad input (also argparse usage errors), 3 not found, 4 refused by a rule.
The database defaults to data/lockbay.db.
"""
from __future__ import annotations

import argparse
import sys

from lockbay.commands import REGISTRY
from lockbay.core.errors import LockbayError
from lockbay.db.connection import session

DEFAULT_DB = "data/lockbay.db"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lockbay", description="Self-storage back office.")
    parser.add_argument("--db", default=DEFAULT_DB, help="database file (default: %(default)s)")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True
    for register in REGISTRY:
        register(sub)
    return parser


def emit(lines: list[str]) -> None:
    for line in lines:
        print(line)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        with session(args.db) as conn:
            lines = args.handler(conn, args)
    except LockbayError as exc:
        print(f"error: {exc.message}", file=sys.stderr)
        return exc.exit_code
    emit(lines)
    return 0
