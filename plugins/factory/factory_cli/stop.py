"""`factory stop`: the Stop hook. Charges fuel, checkpoints, beats, then decides turn control.

Every Stop first charges the turn's fuel, checkpoints an unattended lane and writes the re-waker's
heartbeat, even while background work runs. Claude may end a turn while a command it backgrounded is
still running; the hook continues the turn, naming those tasks (stop_hook.py), unless the turn is
already one a Stop hook continued (stop_hook_active), so it never blocks the same wait twice in a row,
or the fuel is spent. Then continuation.py decides whether open factory work should continue the turn
(DE1). Any error there allows the stop.
"""

from __future__ import annotations

import argparse
import sys

from factory_cli import continuation, fuel, project, resume, stop_hook, waker
from factory_cli.common import Context, FactoryError, event_text


def _handle(args: argparse.Namespace, ctx: Context) -> dict | None:
    del args
    event = stop_hook._parse(event_text())
    notices = []
    spent = False
    operation = "Fuel accounting"
    try:
        spent = fuel.at_stop(ctx, event)
        operation = "Checkpoint"
        for result in resume.at_hook(ctx, event):
            if result.get("skipped_partial"):
                notices.append(f"Checkpoint skipped for {result['ticket']}. Preserve both the staged and working versions "
                               "until their owner reconciles them.")
            elif "error" in result:
                notices.append(f"Checkpoint failed for {result['ticket']}. Check the lane before retrying.")
        operation = "Heartbeat"
        host = str(event.get("session_id") or "") or None
        if project.unattended(ctx, host):
            waker.beat(ctx, host, "stop")  # the re-waker's heartbeat
    except (FactoryError, OSError, ValueError, KeyError, TypeError):
        notices.append(f"{operation} failed. Check session ownership and run status.")
    if not spent and stop_hook.pending(event) and not event.get("stop_hook_active"):
        why = _waiting_on(event)
    else:
        try:
            why = None if spent else continuation.decide(ctx, event)
        except (FactoryError, OSError, ValueError, KeyError, TypeError) as exc:
            sys.stderr.write(f"factory stop: turn control failed, allowing the stop: {exc}\n")
            why = None
    if notices:
        if why:
            why = " ".join([*notices, why])
        else:
            sys.stderr.write(" ".join(notices) + "\n")
    stop_hook.log_fired(why is not None)
    return {"decision": "block", "reason": why} if why else None


def _waiting_on(event: dict) -> str:
    """The background-task block reason, naming up to five tasks."""
    tasks = event.get("background_tasks", event.get("backgroundTasks"))
    items = list(tasks.values()) if isinstance(tasks, dict) else tasks if isinstance(tasks, list) else []
    names = [str(t.get("description") or t.get("command") or t.get("id") or "")[:80] if isinstance(t, dict)
             else str(t)[:80] for t in items]
    names = [n for n in names if n]
    if not names:
        return stop_hook.REASON
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    return f"{stop_hook.REASON} Still running: {'; '.join(names[:5])}{more}."


def register(sub: argparse._SubParsersAction) -> None:
    """Add `stop`. It reads one Stop event on stdin."""
    parser = sub.add_parser("stop", help="Stop hook: block while background work runs or open factory work remains")
    parser.set_defaults(func=_handle)
