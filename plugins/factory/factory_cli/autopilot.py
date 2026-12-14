"""Per-session unattended mode: the sessions the autopilot launcher marked (AUTOPILOT-DESIGN 4).

Unattended is a property of one Claude Code session, not of the project, so a person working
in the same project keeps normal behaviour. The launcher starts Claude Code with
FACTORY_UNATTENDED=1; the SessionStart hook (factory status --hook) then marks the event's
session_id here, again after /clear, a resume or a compaction, since each fires SessionStart.
`factory autopilot mark` marks the calling session (CLAUDE_CODE_SESSION_ID) directly.

The store is .factory/autopilot/sessions.json, kernel state the guard denies to the agent's
tools. Marks are only ever added: no command clears one, and a mark outlives its session
harmlessly because session ids are not reused. Hooks fired inside a subagent carry the main
session's session_id, so a subagent inherits the mark.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

from factory_cli.common import Context, FactoryError, file_lock, now, read_json, write_json

STORE = Path("autopilot") / "sessions.json"


def store_path(ctx: Context) -> Path:
    return ctx.state / STORE


def marked(ctx: Context) -> set[str]:
    """The marked session ids. A corrupt store raises FactoryError(corrupt_state)."""
    path = store_path(ctx)
    if not path.is_file():
        return set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise FactoryError("corrupt_state", f"{path} is unreadable: {exc}") from exc
    sessions = data.get("sessions") if isinstance(data, dict) else None
    if not isinstance(sessions, dict):
        raise FactoryError("corrupt_state", f"{path} has no sessions table")
    return set(sessions)


def mark(ctx: Context, host: str) -> dict:
    """Add host to the store; marking twice keeps the first time."""
    if not host.strip():
        raise FactoryError("no_session", "no Claude Code session to mark: CLAUDE_CODE_SESSION_ID is not set")
    path = store_path(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.parent / ".sessions.lock"):
        data = read_json(path) if path.is_file() else {"schema": 1, "sessions": {}}
        sessions = data.setdefault("sessions", {})
        sessions.setdefault(host, {"marked_at": now()})
        write_json(path, data)
    return {"session": host, "unattended": True}


def _mark(args: argparse.Namespace, ctx: Context) -> dict:
    return mark(ctx, os.environ.get("CLAUDE_CODE_SESSION_ID", ""))


def register(sub: argparse._SubParsersAction) -> None:
    """Add `autopilot mark`."""
    parser = sub.add_parser("autopilot", help="per-session unattended mode for the autopilot launcher")
    inner = parser.add_subparsers(dest="autopilot_command", required=True)
    mark_p = inner.add_parser("mark", help="mark this Claude Code session (CLAUDE_CODE_SESSION_ID) as unattended")
    mark_p.set_defaults(func=_mark)
