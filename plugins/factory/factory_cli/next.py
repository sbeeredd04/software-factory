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
from functools import cache
from pathlib import Path
from typing import Iterator, NamedTuple

from factory_cli import assume, claims, findings, focus, fuel, intent, next_step, pr_tend, project, queue, regress, runs, setup_commit, tickets, unmerged
from factory_cli.common import Context, FactoryError, git_names, run_git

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


def _held_by_other(ctx: Context, ticket: str, session: str | None, hook_host: str | None = None) -> bool:
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    if lock is None or claims.expired(lock):
        return False
    if hook_host:
        session = claims.label(lock, hook_host) or session
    return session is None or not claims.usable(lock, session, str(ctx.project.resolve()), ctx.lane, hook_host)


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
    """{ticket, reason}: the next workable ticket, or null with the reason."""
    if ticket is not None:
        tickets.validate_id(ticket)
    choice, _ = _pick(ctx, session, ticket, for_wake=for_wake)
    return choice


def _inventory(ctx: Context, records: list[dict] | None = None) -> tuple[list[dict], list[str], list[str], list[str], set[str]]:
    if records is None:
        records = runs.list_runs(ctx)
    have_run = {r["ticket"] for r in records}
    fresh, imported = _frozen_without_run(ctx, have_run), _imported_without_run(ctx, have_run)
    landed = sorted(regress.landed(ctx, fresh + imported))
    done = {r["ticket"] for r in records if r.get("phase") == "done"}.union(landed)
    return records, fresh, imported, landed, done


class _Scan(NamedTuple):
    records: list[dict]
    fresh: list[str]
    imported: list[str]
    landed: list[str]
    done: set[str]
    holds: dict[str, str]
    scope: dict[str, list[str] | None] | None
    phase: str | None
    advice: dict[str, str]
    intake: queue.Intake

    def with_waits(self, choice: dict) -> dict:
        """A decision remains a known prerequisite even when selection is suppressed."""
        scope = self.scope or {}
        blocked = {dep for deps in scope.values() for dep in deps or []
                   if dep not in scope or dep in self.holds}
        waits = {dep: note for dep in sorted(blocked) if (note := self.intake.attention(dep))}
        return {**choice, "queue_waits": waits} if waits else choice


def _scan(ctx: Context, target: str | None, selection: tuple[dict[str, str], set[str]] | None = None,
          *, for_pick: bool = False, records: list[dict] | None = None) -> _Scan:
    records, fresh, imported, landed, done = _inventory(ctx, records)
    advice = {}
    intake = queue.Intake(ctx)
    holds, unresolved = selection if selection is not None else queue.selection(ctx, intake=intake, advice=advice)
    done -= unresolved
    scope = phase = None
    if target is not None:
        known = {r["ticket"] for r in records}.union(fresh, imported)
        stopped = {r["ticket"]: r["phase"] for r in records if r.get("phase") in SKIPPED_PHASES}
        phase = stopped.get(target) or ("landed" if target in landed else None)
        if not (for_pick and phase):
            scope = _scope(ctx, target, known - (unresolved - {target}), set(stopped) | done | set(holds), done)
    return _Scan(records, fresh, imported, landed, done, holds, scope, phase, advice, intake)


def focused_tickets(ctx: Context, target: str, *,
                    selection: tuple[dict[str, str], set[str]] | None = None) -> dict[str, list[str] | None]:
    """For hooks, distinguish unrelated work from blocked members of the chain."""
    return _scan(ctx, target, selection).scope or {}


def focused_route(ctx: Context, host: str, target: str, *, scan: _Scan | None = None,
                  resume_selection: tuple[dict[str, str], set[str]] | None = None
                  ) -> tuple[dict[str, list[str] | None], str | None, str]:
    """Use one dependency scan to find a worker whose suggested next command can run."""
    scan = scan or _scan(ctx, target, selection=resume_selection)
    scope = scan.scope or {}
    # A resume command only needs selection when a live claim uses a different label.
    if resume_selection is not None:
        for record in scan.records:
            ticket = record["ticket"]
            if scope.get(ticket) != [] or ticket in scan.holds or record["phase"] in SKIPPED_PHASES:
                continue
            lock = claims.read_lock(runs.runs_dir(ctx), ticket)
            label = claims.label(lock, host)
            if label and label != host and not claims.expired(lock):
                break
        else:
            return scope, None, host
    choice, _ = _pick(ctx, host, target, scan=scan, preview_only=True, hook_host=host)
    ticket = choice["ticket"]
    if ticket:
        lock = claims.read_lock(runs.runs_dir(ctx), ticket)
        if lock and not claims.expired(lock):
            return scope, ticket, claims.label(lock, host) or host
    return scope, ticket, host


def focused_choice(ctx: Context, session: str | None, target: str | None, *, preview_only: bool = False,
                   scan: _Scan | None = None, focus_conflict: str | None = None) -> tuple[dict, dict, list[dict]]:
    """Use one scan for the dependency view, the recommendation and the run list."""
    if target is not None and scan is None:
        scan = _scan(ctx, tickets.validate_id(target))
    if scan is not None and focus_conflict:
        return scan.scope or {}, scan.with_waits({"ticket": None, "focus_conflict": focus_conflict}), scan.records
    choice, scan = _pick(ctx, session, target, preview_only=preview_only, scan=scan)
    if scan is None:  # The day cap stopped selection before a project-wide scan.
        return {}, choice, runs.list_runs(ctx)
    return scan.scope or {}, choice, scan.records


def preview(ctx: Context, session: str | None, target: str | None) -> dict:
    """Reuse the scheduler without preparing commands, capturing the patch or offering more work."""
    choice, _ = _pick(ctx, session, target, preview_only=True)
    return choice


def _pick(ctx: Context, session: str | None, target: str | None, *, preview_only: bool = False,
          for_wake: bool = False, scan: _Scan | None = None, hook_host: str | None = None) -> tuple[dict, _Scan | None]:
    unattended = fuel.binds(ctx, host=hook_host)
    if unattended and fuel.day_over(ctx):
        choice = {"ticket": None, "reason": f"no workable ticket: today's fuel cap is spent ({ctx.prog} fuel show); "
                  "work resumes the next UTC day"}
        return (scan.with_waits(choice) if scan else choice), scan
    scan = scan or _scan(ctx, target, for_pick=True)
    # A tick is attended but its launch checks the unattended day cap.
    choice = _choose(ctx, session, target, scan, preview_only=preview_only, check_all=for_wake or unattended,
                     hook_host=hook_host)
    if scan.scope:
        selected = choice["ticket"]
        run = selected and next((r for r in scan.records if r["ticket"] == selected), None)
        if (run and not ctx.lane and run["phase"] in ("build", "plan", "verify", "ground", "intake")
                and not runs.job_summary(run)["active"]):
            branch = run.get("branch")
            if branch and branch != unmerged.checked_out(ctx) and not unmerged.elsewhere(ctx, branch):
                if review := _checkout_review(ctx, selected, f"refs/heads/{branch}"):
                    choice.update(review)
        if not preview_only and not choice.get("checkout_blocker"):
            if cue := goal_review(ctx, target, selected, scan.scope, scan.records):
                choice["reason"] = cue + " " + choice["reason"]
        choice = scan.with_waits(choice)
        if not selected and (waits := choice.get("queue_waits")):
            choice["reason"] += ". " + next(iter(waits.values()))
    return choice, scan


def goal_review(ctx: Context, goal: str | None, selected: str | None, scope: dict, records: list[dict]) -> str:
    """Check decisions on the path to this prerequisite, excluding unrelated siblings."""
    if not goal or not selected or selected == goal:
        return ""
    try:
        by_ticket = {r["ticket"]: r for r in records}
        sources = [(intent.read_entries(ctx), f"before continuing {selected}")]
        branch = by_ticket.get(selected, {}).get("branch")
        if branch and branch != unmerged.checked_out(ctx):
            try:
                destination = intent.branch_entries(ctx, branch)
            except (FactoryError, OSError, ValueError, LookupError, TypeError, AttributeError, RecursionError):
                destination = None
            if destination is None:
                return f"Check sstack intent show privately after restoring {selected} to confirm the decision for {goal}."
            sources.append((destination, f"after restoring {selected} and before doing more work"))
        if not any(entries for entries, _ in sources):
            return ""
        parents: dict[str, list[str]] = {}
        for ticket, needs in scope.items():
            for dep in needs or ():
                parents.setdefault(dep, []).append(ticket)
        ancestors = set()
        pending = [selected]
        while pending:
            for ticket in parents.get(pending.pop(), ()):
                if ticket not in ancestors:
                    ancestors.add(ticket)
                    pending.append(ticket)
        if len(ancestors) > 1:
            sources = [(assume.ReviewLog.prepare(ctx, entries, ancestors), when) for entries, when in sources]
        for ticket in scope:
            if ticket in ancestors:
                record = by_ticket.get(ticket, {"ticket": ticket})
                for entries, when in sources:
                    if assume.replacement_rulings(ctx, record, entries):
                        return f"A decision for {ticket} changed. Check sstack intent show privately {when}."
    except (FactoryError, OSError, AttributeError, LookupError, TypeError, ValueError, RecursionError):
        pass  # Partial historical records cannot establish a correction.
    return ""


def _checkout_review(ctx: Context, ticket: str, destination: str) -> dict | None:
    """Surface a known refusal without preparing a checkout, inferring permission or changing selection."""
    try:
        setup_commit.keeps(ctx, destination)
    except FactoryError as exc:
        if exc.code == "base_config_changed":
            return {"ticket": ticket, "checkout_blocker": exc.code,
                    "reason": f"{ticket}: {exc.message} Compare the two revisions and reconcile the settings "
                              "before retrying. Preserve the current restrictions."}
    except (OSError, UnicodeError):
        pass
    return None


def _local_choice(ctx: Context, scan: _Scan, first: str, remaining: Iterator[str]) -> tuple[str, dict | None]:
    """Prefer a sibling already on the sealed base when begin would refuse the first import.
    Keep the original choice for recovery if none can proceed. Never simulate a merge here.
    """
    original = first, None
    if (ctx.lane or not scan.intake.state["items"].get(first, {}).get("imported")
            or not any(r.get("phase") == "done" for r in scan.records)):
        return original
    if setup_commit.remotes(ctx):
        return original
    branch = unmerged.checked_out(ctx)
    prior = branch and unmerged.on(ctx, first, branch, records=scan.records)
    if not prior or prior["phase"] != "done" or not (sealed := unmerged.bound(prior)):
        return original
    tips = setup_commit.branches(ctx, [])
    base, head = sealed[-1], tips[0].get(branch)
    if not head or head == base:
        return original

    def touches(key: str) -> bool:
        ticket = tickets.ticket_dir(ctx, key) / tickets.TICKET_FILE
        source = (scan.intake.seen or {}).get(key)
        return (ticket.relative_to(ctx.project).as_posix() in changed or
                bool(source and Path(source["path"]).relative_to(ctx.project.resolve()).as_posix() in changed))

    try:
        changed = set(git_names(ctx.project, "diff", "--name-only", "--no-renames", "-z", base, head))
        config_changed = setup_commit.changed_config(ctx, base, changed)
    except (FactoryError, OSError, UnicodeError):
        return original
    # The first available sibling may sort before or after a saved checkout.
    parent = next((key for key, needs in (scan.scope or {}).items() if needs and touches(key)), None)
    if not config_changed and not parent and not touches(first):
        return original
    shared = unmerged.shared(ctx, tips)
    if shared and (shared[1] == base or not unmerged.holds(ctx, base, shared[1])):
        return original

    def destination(ticket: str) -> str | FactoryError | None:
        # Only predict starts where the sealed commit determines the base.
        source = (scan.intake.seen or {}).get(ticket)
        if (not source or not scan.intake.state["items"].get(ticket, {}).get("imported")
                or f"factory/{ticket}" in tips[0] or unmerged.follows(ctx, ticket, records=scan.records)):
            return None
        try:
            if tickets._parse_after(ticket, source["after_raw"]) not in ([], [prior["ticket"]]):
                return None
            return queue.corrected_base(ctx, ticket, base, head, intake=scan.intake)
        except FactoryError as exc:
            return exc if exc.code == "queue_base" else None
        except (OSError, UnicodeError):
            return None

    start = destination(first)
    if start is None or start == head:
        return original
    try:
        # begin checks work left on another run's branch before it chooses a base.
        dirty = run_git(ctx.project, "--no-optional-locks", "status", "--porcelain", "--no-renames", "-z", "--", ".", ":(exclude).factory")
        if dirty:
            if any(row[:1] not in ("?", " ", "!") for row in dirty.split("\0") if row):
                return first, {"ticket": first, "checkout_blocker": "uncommitted",
                               "reason": f"Review staged work on the current run before starting {first}. Keep the index intact."}
            return original
        if isinstance(start, str):
            if config_changed and (not changed.issubset(setup_commit.FILES) or tickets.meta(ctx, first)["after"]
                                   or setup_commit.beyond(ctx, base, head) != head):
                return first, _checkout_review(ctx, first, base)
            if parent:
                return first, {"ticket": first, "checkout_blocker": "queue_base",
                               "reason": f"Starting {first} at {base[:12]} would leave {parent} behind. "
                                         f"Preserve the request on {branch} and review its changes before switching."}
            return original
    except (FactoryError, OSError, UnicodeError):
        return original
    original = first, {"ticket": first, "checkout_blocker": start.code, "reason": start.message}
    # A change to the goal or any intermediate request could strand the remaining work.
    if config_changed or parent:
        return original
    for other in remaining:
        if isinstance(destination(other), str):
            return other, None
    return original


def _choose(ctx: Context, session: str | None, target: str | None, scan: _Scan, *,
            preview_only: bool, check_all: bool, hook_host: str | None = None) -> dict:
    records, fresh, imported, landed, done, holds, scope, phase, advice, intake = scan
    if target is not None:
        if phase:
            return {"ticket": None, "reason": f"ticket {target} is {phase}"}
        if (target not in scope or target in holds) and (message := intake.attention(target)):
            return {"ticket": None, "reason": message, "queue_attention": True}
        if target not in scope:
            return {"ticket": None, "reason": f"unknown ticket: {target}"}
        records = [r for r in records if r["ticket"] in scope]
        fresh = [t for t in fresh if t in scope]
        imported = [t for t in imported if t in scope]
        landed = []  # _blockers already excludes all finished prerequisites
    skipped: dict[str, list] = {"parked": [], "held": [], "blocked": [], "invalid": [], "merge_ready": [], "fuel": [],
                                "day": [], "waiting": [], "landed": landed}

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

    # Share branch discovery only for this selection. Grants and ancestry still belong to each run.
    branches = cache(setup_commit.branches)
    open_runs: list[dict] = []
    tended: list[tuple[dict, str]] = []
    for record in records:
        if record.get("phase") == "parked":
            skipped["parked"].append(record["ticket"])
        if record.get("phase") in SKIPPED_PHASES or exhausted(record["ticket"], record):
            continue
        # Check corrections here only for pull requests. Merge waits and the chosen step check them separately.
        waiting = pr_tend.waiting(record)
        has_pr = record.get("phase") == "integrate" and pr_tend.pr_of(record) is not None
        struck = (has_pr or waiting) and assume.unheld(record, ctx)
        tend = pr_tend.reason(ctx, record) if has_pr and not struck else None
        if tend and not _held_by_other(ctx, record["ticket"], session, hook_host):
            # In a named chain, settle prerequisites before returning to a pending review.
            if (scope is not None or record["ticket"] in holds) and not workable(record["ticket"]):
                continue
            tended.append((record, tend))
            continue
        if waiting and not struck:
            skipped["waiting"].append(record["ticket"])
            continue
        if next_step.waits(ctx, record, branches=branches):
            skipped["merge_ready"].append(record["ticket"])
            continue
        if _held_by_other(ctx, record["ticket"], session, hook_host):
            skipped["held"].append(record["ticket"])
        elif workable(record["ticket"]):
            open_runs.append(record)
    if tended:
        record, tend = min(tended, key=lambda pair: (_created_at(pair[0]), pair[0]["ticket"]))
        if preview_only:
            return {"ticket": record["ticket"], "reason": "pull request needs attention"}
        tend = tend.replace("--session <session>", project.session_arg(session or claims.host()))
        return {"ticket": record["ticket"], "reason": tend + runs.job_note(record)}
    # The branch list is only a scan aid. Recheck the winner before offering it.
    for best in sorted(open_runs, key=lambda r: (_created_at(r), r["ticket"])):
        if preview_only:
            if not next_step.waits(ctx, best):
                return {"ticket": best["ticket"], "reason": "oldest workable run"}
        elif (step := next_step.candidate(ctx, best, session, claims.host())) is not None:
            return {"ticket": best["ticket"],
                    "reason": f"oldest workable run, in phase {best['phase']}; next: {step}" + runs.job_note(best)}
        skipped["merge_ready"].append(best["ticket"])

    # Keep the first refused checkout for recovery if nothing else in scope can start.
    pending = None

    def recovery(pending: dict) -> dict:
        ticket = pending["ticket"]
        reason = runs.retry_reason(pending) if scope else f"Inspect the previous checkout with {ctx.prog} next --ticket {ticket}."
        choice = {"ticket": ticket, "checkout_blocker": "invalid_branch", "reason": reason}
        if note := advice.get(ticket):
            choice.update(verify_existing=True, reason=f"{note} {reason}")
        return choice

    def eligible(candidates: list[str]) -> Iterator[str]:
        nonlocal pending
        for key in candidates:
            if key in landed or exhausted(key) or not workable(key):
                continue
            if retry := runs.pending_start(ctx, key, queue_state=intake.state):
                pending = pending or retry
            else:
                yield key

    frozen = next(eligible(fresh), None)
    choices = eligible(imported)
    if ticket := frozen or next(choices, None):
        if scope and not frozen and not advice.get(ticket):
            ticket, review = _local_choice(ctx, scan, ticket, choices)
            if review:
                if pending and review["checkout_blocker"] == "queue_base":
                    return recovery(pending)
                return review
        if note := advice.get(ticket):
            choice = {"ticket": ticket, "reason": note, "verify_existing": True}
            if preview_only and not frozen:
                choice["needs_examples"] = True
            return choice
        if frozen:
            return {"ticket": ticket,
                    "reason": f"frozen ticket with no run; create the run with `{ctx.prog} run create`"}
        if preview_only:
            return {"ticket": ticket, "reason": "backlog ticket without frozen examples or a run", "needs_examples": True}
        return {"ticket": ticket,
                "reason": (f"backlog ticket with no frozen examples and no run; start it with "
                           f"`{unmerged.begin_step(ctx, ticket, session or claims.host())}` (begin reads ticket.md itself; never "
                           "put ticket text on a command line), then write and freeze its accept-* examples "
                           "before the change")}
    if pending:
        return recovery(pending)
    none = {"ticket": None, "reason": _none_reason(ctx, skipped)}
    return {**none, "offer": OFFER} if not preview_only and target is None and _offers(ctx, session, skipped, records) else none


def _offers(ctx: Context, session: str | None, skipped: dict[str, list], records: list[dict]) -> bool:
    """True when the backlog is empty (no ticket waits for an answer, a repair or another session), the record holds something to
    go by, the project has not turned the offer off, and an unattended session has worked on something: one that a schedule
    woke for nothing ends without it."""
    if any(items for key, items in skipped.items() if key != "landed") or not intent.version(ctx):
        return False
    return project.says(ctx, "offer") and (not project.unattended(ctx) or any(session in findings.authors(r) for r in records))


def _none_reason(ctx: Context, skipped: dict[str, list]) -> str:
    parts = ["no workable ticket"]
    labels = {
        "parked": "parked run(s) wait on the director",
        "held": "run(s) claimed by other live sessions",
        "blocked": "ticket(s) wait on unfinished tickets",
        "invalid": f"ticket(s) have invalid ticket.md frontmatter; run {ctx.prog} ticket show",
        "merge_ready": "verified run(s) wait at merge-ready for the director's merge authority",
        "fuel": f"run(s) spent their fuel cap ({ctx.prog} fuel show)",
        "day": f"unattended run(s) wait until the next UTC day because today's fuel cap is spent ({ctx.prog} fuel show)",
        "waiting": f"run(s) wait on their pull request's review, checks or merge queue ({ctx.prog} status --work, {ctx.prog} pr sync)",
        "landed": "ticket(s) with no run here landed already, by the history of this branch",
    }
    for key, label in labels.items():
        if skipped[key]:
            parts.append(f"{len(skipped[key])} {label}: {', '.join(skipped[key])}")
    return "; ".join(parts)


def _cmd_next(args: argparse.Namespace, ctx: Context) -> dict:
    target = focus.read(ctx, claims.host() or args.session)
    if target and args.ticket is not None and target != args.ticket:
        raise FactoryError("focus_conflict", f"This session is focused on {target}. Use {ctx.prog} focus to change the goal.")
    return pick(ctx, args.session, target or args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `next [--ticket ID] [--session S]`."""
    parser = sub.add_parser("next", help="pick the next workable ticket")
    parser.add_argument("--ticket", metavar="ID", help="consider only this ticket and its unfinished prerequisites")
    parser.add_argument("--session", help="your session id; your own live claims stay workable")
    parser.set_defaults(func=_cmd_next)
