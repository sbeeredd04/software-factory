"""`factory regress`: the T1 project-wide regression set, local mode (D3 sections 5 and 7).

A ticket is active once it is shipped as far as this checkout can tell: its run is `done` here, or it has no run here
and its landing is in the history of HEAD (landed), since run records stay in the checkout that made them. Its frozen
examples join the regression set. Any other frozen ticket is pending and never reddens the set; regress names the ones it
did not run. Every active ticket's lock is checked before any case runs, so a weakened example is a refusal, not a skip.
Cases run on the working tree only. verify and land have the base side, so they ask more: an example of any other frozen
ticket that holds without the change must hold with it, whoever built that ticket (run_cases).
"""

from __future__ import annotations

import argparse
import re
import subprocess
from collections.abc import Iterable

from factory_cli import fair_base, lanes, leftovers, retire, runs, tally, tickets
from factory_cli.common import Context, FactoryError
from factory_cli.verify_shell import item

ACTIVE_PHASE = "done"
PREFIX = "regress "
UNBUILT = "fails without this change too, and nothing here says that its ticket landed: work that is still to be done"
# The words a landing leaves in the history: the kernel's merge, and the title of its pull request as the server keeps it.
_MERGE = re.compile(r"Merge \S+ \((\S+)\) into \S+\Z")
_SQUASH = re.compile(r"(\S+): .+ \(#\d+\)\Z")
_SERVER = re.compile(r"Merge pull request #\d+ from \S+\n\s*(\S+): ")
_FOUND = ("^Merge .+ into ", "^Merge pull request #", "\\(#[0-9]+\\)$")


def landed(ctx: Context, asked: Iterable[str]) -> dict[str, str]:
    """{ticket: commit} for those of the tickets whose landing is in the history of HEAD: the kernel's merge commit
    (`Merge <branch> (<id>) into <branch>`), or the title that land --remote gives a pull request (`<id>: <subject>`) as
    the server keeps it, in the subject of a squash (`... (#7)`) or below `Merge pull request #7 from ...`. A merge made
    any other way leaves no word of the ticket, and the callers say what they could not tell."""
    asked, found = set(asked), {}
    if not asked:
        return found
    log = subprocess.run(["git", "-C", str(ctx.project), "log", "-E", *(f"--grep={words}" for words in _FOUND),
                          "--format=%H%x1f%B%x1e", "HEAD"], capture_output=True, text=True, errors="surrogateescape")
    for entry in log.stdout.split("\x1e"):
        sha, _, said = entry.strip().partition("\x1f")
        subject = said.partition("\n")[0]
        named = _MERGE.match(subject) or _SQUASH.match(subject) or _SERVER.match(said)
        if named and named.group(1) in asked:
            found.setdefault(named.group(1), sha)
    return found


def _frozen(ctx: Context, exclude: tuple[str, ...] = ()) -> list[str]:
    root = tickets.tickets_root(ctx)
    return [folder.name for folder in (sorted(root.iterdir()) if root.is_dir() else [])
            if folder.name not in exclude and folder.is_dir() and (folder / tickets.LOCK_NAME).is_file()]


def partition(ctx: Context, exclude: tuple[str, ...] = ()) -> tuple[list[str], list[str]]:
    """(active, pending) frozen ticket ids, sorted. Active: its run is done here, or it has no run here and its landing is
    in the history (landed). Unfrozen tickets are in neither."""
    frozen = _frozen(ctx, exclude)
    phases = {ticket: (runs.load(ctx, ticket) or {}).get("phase", "") for ticket in frozen}
    there = landed(ctx, [ticket for ticket in frozen if not phases[ticket]])
    active = [ticket for ticket in frozen if phases[ticket] == ACTIVE_PHASE or ticket in there]
    return active, [ticket for ticket in frozen if ticket not in active]


def mismatched(ctx: Context, active: list[str]) -> list[str]:
    """One line per active ticket whose examples no longer match examples.lock."""
    lines = []
    for ticket in active:
        lock = tickets.verify(ctx, ticket)
        if not lock["ok"]:
            detail = ", ".join(f"{m['path']} {m['reason']}" for m in lock["mismatches"])
            lines.append(f"{ticket}: {detail}")
    return lines


def _red_before(red: list[tuple], evidence: list[dict], timeout: int, base, pending: Iterable[str]) -> None:
    """A red example that is red without the change too is not this change's: inconclusive for an active ticket, since
    another change broke it or its work is not in this checkout; skipped for a pending one, whose work is still to be done.
    One that holds without the change stays red."""
    from factory_cli import verify_examples  # through verify_run, which imports this module

    if not red:
        return
    with base.window():
        for at, ticket, path, command in red:
            before = verify_examples.run_example(path, command, base.ctx.project, timeout, fair_base.base_env(base.ctx))
            if before["result"] != "fail":
                continue
            evidence[at] |= ({"result": "skipped", "detail": UNBUILT} if ticket in pending else {"result": "inconclusive", "detail": (
                "fails without this change too, so another change broke it or its work is not in this checkout: "
                f"{evidence[at]['detail']}")})


def run_cases(ctx: Context, active: list[str], timeout: int, base=None, pending: Iterable[str] = ()) -> list[dict]:
    """Run every runnable example of the active tickets on the working tree. With the base side (verify, land) the
    pending ones run too, and a red example is asked there (_red_before): only one that holds without the change counts
    against it."""
    from factory_cli import verify_run  # verify_run imports this module

    evidence, red = [], []
    asked = [*active, *(pending if base is not None else ())]
    with lanes.mirrored(ctx, asked):
        for ticket in asked:
            gone = retire.retired(ctx, ticket)
            for path in tickets.cases(ctx, ticket):
                rel = path.relative_to(tickets.ticket_dir(ctx, ticket)).as_posix()
                name = f"{PREFIX}{ticket}/{rel}"
                if rel in gone:
                    evidence.append(item(name, "", "skipped", gone[rel]))
                    continue
                command = verify_run.example_command(ctx, path)
                if command is None:
                    evidence.append(item(name, "", "skipped", "no runnable command"))
                    continue
                outcome = verify_run.run_example(path, command, ctx.project, timeout)
                if outcome["result"] == "pass" and (reason := tally.empty_reason(outcome)):
                    evidence.append(item(name, command, "skipped", reason))
                    continue
                if base is not None and outcome["result"] == "fail":
                    red.append((len(evidence), ticket, path, command))
                evidence.append(item(name, command, outcome["result"], outcome["detail"]))
        _red_before(red, evidence, timeout, base, set(pending))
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
    fair_base.recover(ctx)  # a killed base run left the old code in the tree
    with leftovers.quietly(ctx):  # the examples write into the tree as any test run does
        evidence = run_cases(ctx, active, timeout)
    ran = [entry for entry in evidence if entry["result"] != "skipped"]
    failed = [entry for entry in ran if entry["result"] != "pass"]
    if failed:
        names = ", ".join(f"{entry['check'][len(PREFIX):]} ({entry['result']}: {entry['detail']})" for entry in failed)
        raise FactoryError("regression", f"{len(failed)} of {len(ran)} regression cases failed: {names}")
    result = {"ok": True, "active": active, "pending": pending, "cases": len(ran),
              "skipped": len(evidence) - len(ran), "evidence": evidence}
    notes = [] if ran else ["no shipped ticket has a runnable frozen example; nothing was checked"]
    unknown = [ticket for ticket in pending if runs.load(ctx, ticket) is None]
    if unknown:
        notes.append(f"not checked: {', '.join(unknown)}. No run here and no landing in the history of this branch says "
                     "whether that work is in this tree; factory verify asks the base side instead")
    if notes:
        result["note"] = "; ".join(notes)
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
