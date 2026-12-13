"""Shared argument helpers."""
from __future__ import annotations

import argparse

from lockbay.core import dates


def add_day(parser: argparse.ArgumentParser, flag: str = "--on", help_text: str = "the day (default: today)") -> None:
    parser.add_argument(flag, dest=flag.lstrip("-").replace("-", "_"), default=None, help=help_text)


def day_of(value: str | None) -> str:
    """The --on value checked, or today."""
    if value is None:
        return dates.today().isoformat()
    return dates.parse_day(value).isoformat()


def command(sub, name: str, handler, help_text: str) -> argparse.ArgumentParser:
    parser = sub.add_parser(name, help=help_text, description=help_text)
    parser.set_defaults(handler=handler)
    return parser
