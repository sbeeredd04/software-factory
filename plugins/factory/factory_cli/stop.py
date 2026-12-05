"""`factory stop`: the Stop hook. Blocks while background_tasks is non-empty.

Claude may end a turn while a command it backgrounded is still running. The hook
continues the turn until that list is empty. An empty list, or no list, allows the stop.
"""

from __future__ import annotations

import argparse
import sys

from factory_cli import stop_hook
from factory_cli.common import Context


def _handle(args: argparse.Namespace, ctx: Context) -> dict | None:
    del args, ctx
    if stop_hook.evaluate(sys.stdin.read()):
        return stop_hook.block_body()
    return None


def register(sub: argparse._SubParsersAction) -> None:
    """Add `stop`. It reads one Stop event on stdin."""
    parser = sub.add_parser("stop", help="Stop hook: block while background_tasks is non-empty")
    parser.set_defaults(func=_handle)
