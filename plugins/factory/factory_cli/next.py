"""`factory next`: pick the next workable ticket for the loop (ARCHITECTURE.md AD-16).

Workable, in this order:
1. a run that is not done, closed or parked, and not held by another session's live
   claim; oldest run first (by its `created` event), then by ticket id;
2. a frozen ticket (it has examples.lock) with no run record at all; by ticket id;
3. an imported ticket (it has ticket.md, no examples.lock) with no run record; by ticket id
   (approved by the director, 2026-12-13). The fast lane writes and freezes its examples in the run.
A ticket with no run here whose landing is in the history of HEAD (regress.landed) is finished work that another checkout
did: it is never handed out, and it counts as done.
A ticket whose ticket.md lists `after: [ids]` is skipped, with or without a run, until
every listed id is done; an unknown id counts as not done. A ticket
with invalid frontmatter is skipped too. Otherwise ticket is null and the reason says
why, naming parked runs, blocked tickets and invalid tickets. Before all of these, a run in integrate
whose pull request `factory pr sync` found merged, behind, under review (a review or an open thread on
its head), red, or green after a wait (pr_tend.py) is picked with that reason, even at merge-ready. A run
that land --remote released to wait on CI or a merge queue is skipped until then.
When nothing is left and nothing waits for an answer or a repair, `offer` stands beside the null ticket: what the agent ends its
report with. With --ticket, apply the same ordering only to that ticket and its
unfinished prerequisites. Stop without an offer when none can proceed.
"""

from __future__ import annotations

import argparse
import os

from factory_cli import assume, claims, findings, focus, fuel, intent, next_step, pr_tend, project, queue, regress, runs, tickets, unmerged
from factory_cli.common import Context, FactoryError

SKIPPED_PHASES = frozenset({"done", "closed", "parked"})
# H102: at 100 real moments an agent with the person's record named three pieces of work; 42% of them were asked for in the next message
# or the forty after it, 25% of those named without the record, 4% of those named for another moment. The very next message
# nobody foresees (H100), so the person picks and the agent begins none.
OFFER = ("The backlog is empty. Give the user's last messages and the report you are about to send to one fresh factory:ahead agent, "
         "and end that report with its three pieces of work as A, B and C, each with what speaks for it. Begin none of them, open no "
         "ticket for them and keep them off the record: a letter they answer with is a new request, that sentence its ask.")


def _created_at(record: dict) -> str:
    for entry in record.get("history") or []:
        if entry.get("event") == "created":
            return str(entry.get("at", ""))
    return ""


def _held_by_other(ctx: Context, ticket: str, session: str | None) -> bool:
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    if lock is None or claims.expired(lock):
        return False
    return session is None or not claims.usable(lock, session, str(ctx.project.resolve()), ctx.lane)


def _frozen_without_run(ctx: Context, have_run: set[str]) -> list[str]:
    root = tickets.tickets_root(ctx)
    if not root.is_dir():
        return []
    return sorted(
        path.parent.name for path in root.glob(f"*/{tickets.LOCK_NAME}")
        if path.parent.name not in have_run and tickets._valid_id(path.parent.name)
    )


def _imported_without_run(ctx: Context, have_run: set[str]) -> list[str]:
    root = tickets.tickets_root(ctx)
    if not root.is_dir():
        return []
    return sorted(
        path.parent.name for path in root.glob("*/ticket.md")
        if path.parent.name not in have_run and tickets._valid_id(path.parent.name)
        and not (path.parent / tickets.LOCK_NAME).is_file()
    )


def _blockers(ctx: Context, ticket: str, done: set[str]) -> list[str] | None:
    """Ids in `after` that are not done yet; None when the ticket's frontmatter is invalid."""
    try:
        after = tickets.meta(ctx, ticket)["after"]
    except FactoryError:
        return None
    return [dep for dep in after if dep not in done]


def _scope(ctx: Context, target: str, known: set[str], stopped: set[str], done: set[str]) -> dict[str, list[str] | None]:
    """Read each reachable ticket's blockers once, even for a cycle or a shared prerequisite."""
    scope: dict[str, list[str] | None] = {}
    pending = [target]
    while pending:
        ticket = pending.pop()
        if ticket in scope or ticket not in known:
            continue
        scope[ticket] = [] if ticket in stopped else _blockers(ctx, ticket, done)
        pending.extend(scope[ticket] or [])
    return scope


def pick(ctx: Context, session: str | None = None, ticket: str | None = None, *, for_wake: bool = False) -> dict:
    """{ticket, reason}: the next workable ticket, or null with the reason; <session> in the reason becomes the
    given session, or this Claude Code session's id, so the command it names can be run as written."""
    if ticket is not None:
        tickets.validate_id(ticket)
    picked = _pick(ctx, session, ticket, for_wake=for_wake)
    real = session or os.environ.get("CLAUDE_CODE_SESSION_ID")
    if real and isinstance(picked.get("reason"), str):
        picked["reason"] = picked["reason"].replace("<session>", real)
    return picked


def _inventory(ctx: Context) -> tuple[list[dict], list[str], list[str], list[str], set[str]]:
    records = runs.list_runs(ctx)
    have_run = {r["ticket"] for r in records}
    fresh, imported = _frozen_without_run(ctx, have_run), _imported_without_run(ctx, have_run)
    landed = sorted(regress.landed(ctx, fresh + imported))
    done = {r["ticket"] for r in records if r.get("phase") == "done"}.union(landed)
    return records, fresh, imported, landed, done


def focused_tickets(ctx: Context, target: str) -> dict[str, list[str] | None]:
    """For hooks, distinguish unrelated work from blocked members of the chain."""
    records, fresh, imported, _, done = _inventory(ctx)
    known = {r["ticket"] for r in records}.union(fresh, imported)
    stopped = {r["ticket"] for r in records if r.get("phase") in SKIPPED_PHASES}
    holds, unresolved = queue.selection(ctx)
    done -= unresolved
    return _scope(ctx, target, known - (unresolved - {target}), stopped | done | set(holds), done)


def preview(ctx: Context, session: str | None, target: str | None) -> dict:
    """Reuse the scheduler without preparing commands, capturing the patch or offering more work."""
    return _pick(ctx, session, target, preview_only=True)


def _pick(ctx: Context, session: str | None, target: str | None, *, preview_only: bool = False,
          for_wake: bool = False) -> dict:
    unattended = fuel.binds(ctx)
    if unattended and fuel.day_over(ctx):
        return {"ticket": None, "reason": "no workable ticket: today's fuel cap is spent (factory fuel show); "
                "work resumes the next UTC day"}
    records, fresh, imported, landed, done = _inventory(ctx)
    scope = None
    holds, unresolved = queue.selection(ctx)
    done -= unresolved
    if target is not None:
        known = {r["ticket"] for r in records}.union(fresh, imported)
        if target not in known:
            return {"ticket": None, "reason": f"unknown ticket: {target}"}
        stopped = {r["ticket"]: r["phase"] for r in records if r.get("phase") in SKIPPED_PHASES}
        if target in landed or target in stopped:
            return {"ticket": None, "reason": f"ticket {target} is {stopped.get(target, 'landed')}"}
        scope = _scope(ctx, target, known - (unresolved - {target}), set(stopped) | set(holds), done)
        records = [r for r in records if r["ticket"] in scope]
        fresh = [t for t in fresh if t in scope]
        imported = [t for t in imported if t in scope]
        landed = []  # _blockers already excludes all finished prerequisites
    skipped: dict[str, list] = {"parked": [], "held": [], "blocked": [], "invalid": [], "merge_ready": [], "fuel": [],
                                "day": [], "waiting": [], "landed": landed}

    # The tick itself is attended. Its launch will be unattended, and the tick checks the day before launch.
    check_all = for_wake or unattended
    sticky = any(r.get("unattended") for r in records)
    spent = fuel.spent_runs(ctx) if check_all or sticky else set()
    # An attended caller can still claim ordinary runs on a spent day.
    day_spent = not check_all and sticky and fuel.day_over(ctx)

    def exhausted(ticket: str, record: dict | None = None) -> bool:
        if ticket in spent and (check_all or fuel.binds(ctx, record)):
            skipped["fuel"].append(ticket)
            return True
        if day_spent and record and record.get("unattended"):
            # A new claim would fail. Live claims still go through the ownership check below.
            lock = claims.read_lock(runs.runs_dir(ctx), ticket)
            if lock is None or claims.expired(lock):
                skipped["day"].append(ticket)
                return True
        return False

    def workable(ticket: str) -> bool:
        reason = holds.get(ticket)
        if reason:
            if preview_only:
                reason = "queue hold"
            skipped["blocked"].append(f"{ticket} ({reason})")
            return False
        blockers = scope[ticket] if scope is not None else _blockers(ctx, ticket, done)
        if blockers is None:
            skipped["invalid"].append(ticket)
        elif blockers:
            skipped["blocked"].append(f"{ticket} (after {', '.join(blockers)})")
        return blockers == []

    open_runs: list[dict] = []
    tended: list[tuple[dict, str]] = []
    for record in records:
        if record.get("phase") == "parked":
            skipped["parked"].append(record["ticket"])
        if record.get("phase") in SKIPPED_PHASES or exhausted(record["ticket"], record):
            continue
        struck = assume.unheld(record)  # work of its own: no pull request is waited for, and none lands
        tend = pr_tend.reason(ctx, record) if record.get("phase") == "integrate" and not struck else None
        if tend and not _held_by_other(ctx, record["ticket"], session):
            # In a named chain, settle prerequisites before returning to a pending review.
            if (scope is not None or record["ticket"] in holds) and not workable(record["ticket"]):
                continue
            tended.append((record, tend))
            continue
        if pr_tend.waiting(record) and not struck:
            skipped["waiting"].append(record["ticket"])
            continue
        if next_step.waits(ctx, record):
            skipped["merge_ready"].append(record["ticket"])
            continue
        if _held_by_other(ctx, record["ticket"], session):
            skipped["held"].append(record["ticket"])
        elif workable(record["ticket"]):
            open_runs.append(record)
    if tended:
        record, tend = min(tended, key=lambda pair: (_created_at(pair[0]), pair[0]["ticket"]))
        if preview_only:
            return {"ticket": record["ticket"], "reason": "pull request needs attention"}
        return {"ticket": record["ticket"], "reason": tend + runs.job_note(record)}
    if open_runs:
        best = min(open_runs, key=lambda r: (_created_at(r), r["ticket"]))
        if preview_only:
            return {"ticket": best["ticket"], "reason": "oldest workable run"}
        return {"ticket": best["ticket"],
                "reason": f"oldest workable run, in phase {best['phase']}; next: {next_step.step(ctx, best, session, claims.host())}"
                          + runs.job_note(best)}
    fresh = [t for t in fresh if t not in landed and not exhausted(t) and workable(t)]
    if fresh:
        return {"ticket": fresh[0],
                "reason": "frozen ticket with no run; create the run with `factory run create`"}
    imported = [t for t in imported if t not in landed and not exhausted(t) and workable(t)]
    if imported:
        if preview_only:
            return {"ticket": imported[0], "reason": "backlog ticket without frozen examples or a run", "needs_examples": True}
        return {"ticket": imported[0],
                "reason": (f"backlog ticket with no frozen examples and no run; start it with "
                           f"`{unmerged.begin_step(ctx, imported[0], session or '<session>')}` (begin reads ticket.md itself; never "
                           "put ticket text on a command line), then write and freeze its accept-* examples "
                           "before the change")}
    none = {"ticket": None, "reason": _none_reason(skipped)}
    return {**none, "offer": OFFER} if not preview_only and target is None and _offers(ctx, session, skipped, records) else none


def _offers(ctx: Context, session: str | None, skipped: dict[str, list], records: list[dict]) -> bool:
    """True when the backlog is empty (no ticket waits for an answer, a repair or another session), the record holds something to
    go by, the project has not turned the offer off, and an unattended session has worked on something: one that a schedule
    woke for nothing ends without it."""
    if any(items for key, items in skipped.items() if key != "landed") or not intent.version(ctx):
        return False
    return project.says(ctx, "offer") and (not project.unattended(ctx) or any(session in findings.authors(r) for r in records))


def _none_reason(skipped: dict[str, list]) -> str:
    parts = ["no workable ticket"]
    labels = {
        "parked": "parked run(s) wait on the director",
        "held": "run(s) claimed by other live sessions",
        "blocked": "ticket(s) wait on unfinished tickets",
        "invalid": "ticket(s) have invalid ticket.md frontmatter; run factory ticket show",
        "merge_ready": "verified run(s) wait at merge-ready for the director's merge authority",
        "fuel": "run(s) spent their fuel cap (factory fuel show)",
        "day": "unattended run(s) wait until the next UTC day because today's fuel cap is spent (factory fuel show)",
        "waiting": "run(s) wait on their pull request's review, checks or merge queue (factory status --work, factory pr sync)",
        "landed": "ticket(s) with no run here landed already, by the history of this branch",
    }
    for key, label in labels.items():
        if skipped[key]:
            parts.append(f"{len(skipped[key])} {label}: {', '.join(skipped[key])}")
    return "; ".join(parts)


def _cmd_next(args: argparse.Namespace, ctx: Context) -> dict:
    target = focus.read(ctx, claims.host() or args.session)
    if target and args.ticket is not None and target != args.ticket:
        raise FactoryError("focus_conflict", f"This session is focused on {target}. Use factory focus to change the goal.")
    return pick(ctx, args.session, target or args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `next [--ticket ID] [--session S]`."""
    parser = sub.add_parser("next", help="pick the next workable ticket")
    parser.add_argument("--ticket", metavar="ID", help="consider only this ticket and its unfinished prerequisites")
    parser.add_argument("--session", help="your session id; your own live claims stay workable")
    parser.set_defaults(func=_cmd_next)
