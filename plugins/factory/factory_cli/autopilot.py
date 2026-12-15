"""Per-session unattended mode: the sessions the autopilot launcher marked (AUTOPILOT-DESIGN 4).

Unattended is a property of one Claude Code session, not of the project, so a person working
in the same project keeps normal behaviour. The launcher starts Claude Code with
FACTORY_UNATTENDED=1; the SessionStart hook (factory status --hook) then marks the event's
session_id here, again after /clear, a resume or a compaction, since each fires SessionStart.
`factory autopilot mark` marks the calling session (CLAUDE_CODE_SESSION_ID) directly.

The store is .factory/autopilot/sessions.json, kernel state the guard denies to the agent's
tools and git ignores. Only the director clears a mark, from their own shell:
`factory autopilot unmark ID` refuses in an unattended process, and the guard denies it in a
marked session. A mark left alone outlives its session, since session ids are not reused; it
keeps autopilot active (land_approve.active), so `land --approve` stays refused until the
director unmarks every autopilot session. Unmarking does not make an unattended run attended again (claims.py keeps that per run). Hooks fired inside a subagent carry the main
session's session_id, so a subagent inherits the mark.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from factory_cli.common import Context, FactoryError, file_lock, now, read_json, write_json

STORE = Path("autopilot") / "sessions.json"


def terminal() -> bool:
    """stdin is a terminal: the director's own shell. Defence in depth, not a hard gate: a process can
    open a pseudo-terminal for its child, so this only stops a plain call from an agent's Bash tool."""
    try:
        return sys.stdin is not None and sys.stdin.isatty()
    except (ValueError, OSError):
        return False


def under_claude() -> bool:
    """A claude process is among this process's ancestors (ps; an unreadable table counts as yes)."""
    pid = os.getppid()
    for _ in range(64):
        if pid <= 1:
            return False
        try:
            proc = subprocess.run(["ps", "-o", "ppid=,comm=", "-p", str(pid)], capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.SubprocessError):
            return True
        parts = proc.stdout.split(None, 1)
        if proc.returncode != 0 or len(parts) != 2 or not parts[0].isdigit():
            return True
        if Path(parts[1].strip()).name == "claude":
            return True
        pid = int(parts[0])
    return True


def require_terminal(code: str, step: str) -> None:
    """The director's own shell: a terminal on stdin and no claude process above. Not a hard gate either:
    a process orphaned to init has no claude above it (ARCHITECTURE.md, threat model)."""
    if not terminal() or under_claude():
        raise FactoryError(code, f"{step} is the director's step and needs a terminal on stdin with no Claude "
                           "Code process above it; run it from your own shell, not from an agent's tool or a script")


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


def unmark(ctx: Context, host: str) -> dict:
    """Remove host from the store. The caller has checked that this process is attended."""
    path = store_path(ctx)
    if not path.is_file():
        return {"session": host, "removed": False}
    marked(ctx)  # a corrupt store raises instead of being rewritten
    with file_lock(path.parent / ".sessions.lock"):
        data = read_json(path)
        removed = data["sessions"].pop(host, None) is not None
        if removed:
            write_json(path, data)
    return {"session": host, "removed": removed}


def _unmark(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import project  # project reads the store through this module

    if project.unattended(ctx):
        raise FactoryError("unmark_refused", "an unattended session cannot clear a mark; the marks are the "
                           "director's, cleared from a shell that is not an autopilot session")
    require_terminal("unmark_refused", "autopilot unmark")
    return unmark(ctx, args.session)


def _mark(args: argparse.Namespace, ctx: Context) -> dict:
    return mark(ctx, os.environ.get("CLAUDE_CODE_SESSION_ID", ""))


def register(sub: argparse._SubParsersAction) -> None:
    """Add `autopilot mark`, `autopilot unmark`, `autopilot wake` and `autopilot waker`."""
    parser = sub.add_parser("autopilot", help="per-session unattended mode for the autopilot launcher")
    inner = parser.add_subparsers(dest="autopilot_command", required=True)
    mark_p = inner.add_parser("mark", help="mark this Claude Code session (CLAUDE_CODE_SESSION_ID) as unattended")
    mark_p.set_defaults(func=_mark)
    unmark_p = inner.add_parser("unmark", help="the director's step: clear a session's unattended mark; "
                                "refused in an unattended session")
    unmark_p.add_argument("session", help="the Claude Code session id to unmark")
    unmark_p.set_defaults(func=_unmark)
    from factory_cli import waker  # the re-waker's tick and schedule live beside the marks

    waker.register(inner)
