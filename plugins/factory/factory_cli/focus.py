"""One optional ticket per session. Scheduling context only, never a claim or authority."""

from __future__ import annotations

import argparse

from factory_cli import claims, runs, tickets
from factory_cli.common import Context, FactoryError, file_lock, read_json, write_json


def _sessions(ctx: Context) -> dict[str, str]:
    path = ctx.state / "cache" / "focus.json"
    if not path.exists():
        return {}
    doc = read_json(path)
    sessions = doc.get("sessions") if isinstance(doc, dict) and doc.get("schema") == 1 else None
    if not isinstance(sessions, dict) or not all(
        key.strip() and isinstance(value, str) and tickets._valid_id(value)
        for key, value in sessions.items()
    ):
        raise FactoryError("corrupt_state", "Invalid session focus. Restore the record before selecting more work.")
    return sessions


def read(ctx: Context, host: str | None) -> str | None:
    return _sessions(ctx).get(host) if host else None


def save(ctx: Context, host: str, ticket: str | None) -> None:
    if not host.strip():
        raise FactoryError("no_session", "Use --session S outside the host to name the session whose focus to change.")
    if ticket is not None:
        tickets.validate_id(ticket)
    cache = ctx.state / "cache"
    with file_lock(cache / ".focus.lock"):
        sessions = _sessions(ctx)
        if sessions.get(host) == ticket:
            return
        if ticket is None:
            sessions.pop(host, None)
        else:
            sessions[host] = ticket
        write_json(cache / "focus.json", {"schema": 1, "sessions": sessions})


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    host = claims.host() or args.session or ""
    if args.ticket is not None:
        ticket = tickets.validate_id(args.ticket)
        folder = tickets.tickets_root(ctx) / ticket
        if not (runs.record_path(ctx, ticket).is_file() or (folder / "ticket.md").is_file()
                or (folder / tickets.LOCK_NAME).is_file()):
            raise FactoryError("not_found", f"Unknown ticket {ticket}. Import it or start its run before setting focus.")
    if args.clear or args.ticket is not None:
        runs._require_host(ctx)
        save(ctx, host, args.ticket)
    return {"ticket": read(ctx, host)}


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("focus", help="show or change the session's target for next and resume")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--ticket", metavar="ID", help="keep this existing goal and its unfinished prerequisites")
    action.add_argument("--clear", action="store_true", help="return this session to the ordinary queue")
    parser.add_argument("--session", help="session id outside the host")
    parser.set_defaults(func=_command)
