"""`factory stop`: the Stop hook. Blocks while background work runs, then decides turn control.

Claude may end a turn while a command it backgrounded is still running. The hook continues the
turn until that list is empty (stop_hook.py). Then continuation.py decides whether open factory
work should continue the turn (DE1). Any error there allows the stop.
"""

from __future__ import annotations

import argparse
import sys

from factory_cli import continuation, fuel, project, resume, stop_hook, waker
from factory_cli.common import Context, FactoryError


def _handle(args: argparse.Namespace, ctx: Context) -> dict | None:
    del args
    event = stop_hook._parse(sys.stdin.read())
    if stop_hook.pending(event):
        stop_hook.log_fired(True)
        return stop_hook.block_body()
    try:
        spent = fuel.at_stop(ctx, event)
        resume.at_hook(ctx, event)  # unattended: the lane's edits survive a crash as a wip commit
        host = str(event.get("session_id") or "") or None
        if project.unattended(ctx, host):
            waker.beat(ctx, host, "stop")  # the re-waker's heartbeat
    except (FactoryError, OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"factory stop: fuel accounting failed: {exc}\n")
        spent = False
    try:
        why = None if spent else continuation.decide(ctx, event)
    except (FactoryError, OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"factory stop: turn control failed, allowing the stop: {exc}\n")
        why = None
    stop_hook.log_fired(why is not None)
    return {"decision": "block", "reason": why} if why else None


def register(sub: argparse._SubParsersAction) -> None:
    """Add `stop`. It reads one Stop event on stdin."""
    parser = sub.add_parser("stop", help="Stop hook: block while background work runs or open factory work remains")
    parser.set_defaults(func=_handle)
