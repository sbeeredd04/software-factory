"""`factory next`: pick the next workable ticket for the loop (SPINE AD-16).

Workable, in this order:
1. a run that is not done, closed or parked, and not held by another session's live
   claim; oldest run first (by its `created` event), then by ticket id;
2. a frozen ticket (it has examples.lock) with no run record at all; by ticket id.
Otherwise ticket is null and the reason says why, naming parked runs that wait on
the developer.
"""

from __future__ import annotations

import argparse

from factory_cli import claims, runs, tickets
from factory_cli.common import Context

SKIPPED_PHASES = frozenset({"done", "closed", "parked"})


def _created_at(record: dict) -> str:
    for entry in record.get("history") or []:
        if entry.get("event") == "created":
            return str(entry.get("at", ""))
    return ""


def _held_by_other(ctx: Context, ticket: str, session: str | None) -> bool:
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    if lock is None or claims.expired(lock):
        return False
    return session is None or lock.get("session") != session


def _frozen_without_run(ctx: Context, have_run: set[str]) -> list[str]:
    root = tickets.tickets_root(ctx)
    if not root.is_dir():
        return []
    return sorted(
        path.parent.name for path in root.glob(f"*/{tickets.LOCK_NAME}")
        if path.parent.name not in have_run and tickets._valid_id(path.parent.name)
    )


def pick(ctx: Context, session: str | None = None) -> dict:
    """{ticket, reason}: the next workable ticket, or null with the reason."""
    records = runs.list_runs(ctx)
    parked = [r["ticket"] for r in records if r.get("phase") == "parked"]
    held: list[str] = []
    open_runs: list[dict] = []
    for record in records:
        if record.get("phase") in SKIPPED_PHASES:
            continue
        if _held_by_other(ctx, record["ticket"], session):
            held.append(record["ticket"])
            continue
        open_runs.append(record)
    if open_runs:
        best = min(open_runs, key=lambda r: (_created_at(r), r["ticket"]))
        return {"ticket": best["ticket"],
                "reason": f"oldest workable run, in phase {best['phase']}; claim it and continue"}
    fresh = _frozen_without_run(ctx, {r["ticket"] for r in records})
    if fresh:
        return {"ticket": fresh[0],
                "reason": "frozen ticket with no run; create the run with `factory run create`"}
    return {"ticket": None, "reason": _none_reason(parked, held)}


def _none_reason(parked: list[str], held: list[str]) -> str:
    parts = ["no workable ticket"]
    if parked:
        parts.append(f"{len(parked)} parked run(s) wait on the developer: {', '.join(parked)}")
    if held:
        parts.append(f"{len(held)} run(s) claimed by other live sessions: {', '.join(held)}")
    return "; ".join(parts)


def _cmd_next(args: argparse.Namespace, ctx: Context) -> dict:
    return pick(ctx, args.session)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `next [--session S]`."""
    parser = sub.add_parser("next", help="pick the next workable ticket")
    parser.add_argument("--session", help="your session id; your own live claims stay workable")
    parser.set_defaults(func=_cmd_next)
