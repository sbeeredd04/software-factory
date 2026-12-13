"""`factory regress`: the T1 project-wide regression set, local mode (D3 sections 5 and 7).

A ticket is active once its run is `done`: its frozen examples join the regression set.
A frozen ticket whose run is not done is pending and never reddens the set. Every active
ticket's lock is checked before any case runs, so a weakened example is a refusal, not a
skip. Cases run on the working tree only; discrimination against the base is the job of
`factory verify` for the ticket that introduced them.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from factory_cli import lanes, runs, tickets
from factory_cli.common import Context, FactoryError

ACTIVE_PHASE = "done"
PREFIX = "regress "


def partition(ctx: Context, exclude: tuple[str, ...] = ()) -> tuple[list[str], list[str]]:
    """(active, pending) frozen ticket ids, sorted. Unfrozen tickets are in neither."""
    root = tickets.tickets_root(ctx)
    if not root.is_dir():
        return [], []
    active: list[str] = []
    pending: list[str] = []
    for folder in sorted(root.iterdir()):
        ticket = folder.name
        if ticket in exclude or not folder.is_dir() or not (folder / tickets.LOCK_NAME).is_file():
            continue
        record = runs.load(ctx, ticket)
        phase = record.get("phase") if isinstance(record, dict) else None
        (active if phase == ACTIVE_PHASE else pending).append(ticket)
    return active, pending


def mismatched(ctx: Context, active: list[str]) -> list[str]:
    """One line per active ticket whose examples no longer match examples.lock."""
    lines = []
    for ticket in active:
        lock = tickets.verify(ctx, ticket)
        if not lock["ok"]:
            detail = ", ".join(f"{m['path']} {m['reason']}" for m in lock["mismatches"])
            lines.append(f"{ticket}: {detail}")
    return lines


def _case_files(ctx: Context, ticket: str) -> list[Path]:
    base = tickets.ticket_dir(ctx, ticket)
    return [base / rel for rel in sorted(tickets.hash_examples(base))]


def run_cases(ctx: Context, active: list[str], timeout: int) -> list[dict]:
    """Run every runnable example of the active tickets on the working tree."""
    from factory_cli import verify_run  # verify_run imports this module

    evidence = []
    with lanes.mirrored(ctx, active):
        for ticket in active:
            for path in _case_files(ctx, ticket):
                name = f"{PREFIX}{ticket}/{path.relative_to(tickets.ticket_dir(ctx, ticket)).as_posix()}"
                command = verify_run.example_command(ctx, path)
                if command is None:
                    evidence.append(verify_run.item(name, "", "skipped", "no runnable command"))
                    continue
                outcome = verify_run.run_example(path, command, ctx.project, timeout)
                evidence.append(verify_run.item(name, command, outcome["result"], outcome["detail"]))
    return evidence


def regress(ctx: Context, exclude: tuple[str, ...], timeout: int) -> dict:
    """Run the set. Refuse on a lock mismatch or on any failing case."""
    if timeout <= 0:
        raise FactoryError("invalid_timeout", "--timeout must be a positive number of seconds")
    for ticket in exclude:
        tickets.validate_id(ticket)
    active, pending = partition(ctx, exclude)
    bad = mismatched(ctx, active)
    if bad:
        raise FactoryError("mismatch", "frozen examples changed after freeze; nothing ran: " + "; ".join(bad))
    evidence = run_cases(ctx, active, timeout)
    ran = [item for item in evidence if item["result"] != "skipped"]
    failed = [item for item in ran if item["result"] != "pass"]
    if failed:
        names = ", ".join(f"{item['check'][len(PREFIX):]} ({item['result']}: {item['detail']})" for item in failed)
        raise FactoryError("regression", f"{len(failed)} of {len(ran)} regression cases failed: {names}")
    result = {"ok": True, "active": active, "pending": pending, "cases": len(ran),
              "skipped": len(evidence) - len(ran), "evidence": evidence}
    if not ran:
        result["note"] = "no shipped ticket has a runnable frozen example; nothing was checked"
    return result


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import verify_run

    timeout = verify_run.EXAMPLE_TIMEOUT if args.timeout is None else args.timeout
    return regress(ctx, tuple(args.exclude or ()), timeout)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `regress [--exclude ID]... [--timeout S]`."""
    parser = sub.add_parser("regress", help="re-run every shipped ticket's frozen examples (T1)")
    parser.add_argument("--exclude", action="append", metavar="ID", help="leave a ticket out; repeatable")
    parser.add_argument("--timeout", type=int, help="seconds for each case; default 60")
    parser.set_defaults(func=_handle)
