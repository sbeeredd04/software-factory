"""Local work at a glance. No ticket text, job output, patch capture or grant of authority."""
from __future__ import annotations

from contextlib import ExitStack
import json
import os
from pathlib import Path
import stat

from factory_cli import assignment, assume, claims, focus, next as scheduler, next_step, pr_tend, project, runs, setup, setup_commit, tickets, unmerged
from factory_cli.common import Context, FactoryError, read_json


def _last_verdict(record: dict) -> dict | None:
    entry = runs.latest_verification(record)
    if not entry:
        return None
    detail = entry["detail"]
    binding = detail.get("binding") or {}
    evidence = detail.get("evidence") or []
    results, label = next_step.check_summary(detail)
    last = {"result": detail["verdict"], "at": entry.get("at"), "head": binding.get("head"),
            "diff_sha256": binding.get("diff_sha256"), "checks": dict(results)}
    if label:
        last["failed_check"] = label
    if detail["verdict"] == "pass" and detail.get("kernel_checks") is True:
        last.update(runs.example_skips(record.get("ticket", ""), evidence))
    if detail["verdict"] == "pass" and (missing := runs.unconfirmed_examples(record.get("ticket", ""), detail)):
        last["unconfirmed_examples"] = len(missing)
    if paths := runs.unconfirmed_change_tests(detail):
        last["unconfirmed_change_tests"] = len(paths)
    return last


def _row(ctx: Context, record: dict, session: str | None, head: str | None, intent_cache: dict) -> dict:
    ticket = tickets.validate_id(record["ticket"])
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    state = "released" if lock is None else "expired" if claims.expired(lock) else "live"
    owner = None
    if state == "live":
        owner = lock.get("session")
        if session:
            mine = claims.usable(lock, session, str(ctx.project.resolve()), ctx.lane)
            state = "owned" if mine else "held_elsewhere"
    path = (lock or {}).get("worktree")
    summary = runs.job_summary(record)
    jobs = {"started_without_exit": summary["active"], "latest_exit": summary["latest"]}
    if "earlier_failures" in summary:
        jobs["earlier_failures"] = summary["earlier_failures"]
    return {"ticket": ticket, "phase": record["phase"], "branch": record.get("branch"),
            "checkout": os.path.relpath(path, ctx.project) if path else None,
            "claim": state, "owner": owner, "lease_until": (lock or {}).get("lease_until"),
            "local_brief": assignment.local_state(ctx, record, head, intent_cache),
            "last_verdict": _last_verdict(record), "question_pending": bool(record.get("question")),
            "jobs": jobs}


def _blocker(ctx: Context, chosen: str | None, active: list[dict]) -> str | None:
    if not claims.host() and project.unattended(ctx):
        return "no_session"
    if not chosen:
        return None
    for other, _ in claims.occupants(runs.runs_dir(ctx), chosen, str(ctx.project.resolve())):
        if (runs.load(ctx, other) or {}).get("phase") not in runs.IDLE:
            return "checkout_in_use"
    if not any(row["ticket"] == chosen for row in active):
        # The same first-start check as begin. Keep Git status from refreshing the index.
        original = os.environ.get("GIT_OPTIONAL_LOCKS")
        try:
            os.environ["GIT_OPTIONAL_LOCKS"] = "0"
            setup_commit.require(ctx)
        except FactoryError as exc:
            return exc.code
        finally:
            if original is None:
                os.environ.pop("GIT_OPTIONAL_LOCKS", None)
            else:
                os.environ["GIT_OPTIONAL_LOCKS"] = original
    return None


def _action(view: dict, correction: bool = False, session: str | None = None) -> str:
    if view["runtime"] != "configured":
        return "Inspect setup with sstack doctor before taking work."
    if view["blocker"] == "no_session":
        return "Confirm the unattended host session before taking work."
    if view["blocker"] == "checkout_in_use":
        return "Another worker holds this checkout. Wait or use a separate authorized checkout."
    if view["blocker"] and view["blocker"] == view["selection"].get("checkout_blocker"):
        return view["selection"]["reason"]
    if view["blocker"]:
        return "Review the Git or setup blocker separately before starting. Confirm permission for any setup commit."
    ticket = view["selection"]["ticket"]
    if not ticket:
        if view["selection"].get("queue_attention"):
            return view["selection"]["reason"]
        for row in view["runs"]:
            if row["question_pending"]:
                return f"Wait for a decision from the director on {row['ticket']}. Inspect it privately with sstack run show {row['ticket']}."
        waits = [r["wait"] for r in view["runs"] if r.get("wait")]
        if waits:
            return min(waits, key=lambda w: w["owner"] == "github")["next"]
        if notes := view["selection"].get("queue_waits"):
            return next(iter(notes.values()))
        return "Check the selection reason and any pending question. No work selected."
    row = next((r for r in view["runs"] if r["ticket"] == ticket), None)
    if row is None:
        if view["selection"].get("verify_existing"):
            return view["selection"]["reason"]
        if view["selection"].get("needs_examples"):
            return "Confirm scope, then use sstack begin ID --session S if authorized. Freeze examples before editing."
        return "Confirm scope and inspect frozen examples before creating a run."
    if row["claim"] in ("live", "held_elsewhere"):
        return "Confirm the live owner before continuing."
    if row["branch"] != view["branch"] or (row["claim"] == "owned" and row["checkout"] != "."):
        return "Locate the run branch in its checkout and check the claim there."
    if row["claim"] != "owned":
        return "Review the named assignment and recover a claim before continuing."
    if row["phase"] == "integrate":
        if correction:
            return ("A correction needs review. Read sstack intent show and verify the current decision. "
                    "For work already merged, check sstack next for a follow-up.")
        advice = "Recheck the patch, reviews and approvals before integration."
        last = row.get("last_verdict") or {}
        if last.get("head") and last["head"] == view["revision"]:
            if count := last.get("unconfirmed_change_tests"):
                advice = (f"The last pass could not confirm coverage for {count} changed test file{'s' if count != 1 else ''}. "
                          f"Inspect privately with sstack run show {ticket} --check change-test. " + advice)
            if skipped := assume.example_skips(last):
                advice = f"{skipped.capitalize()}. " + advice
            if count := last.get("unconfirmed_examples"):
                advice = (f"The last pass left {count} frozen example{'s' if count != 1 else ''} unconfirmed. "
                          f"Inspect privately with sstack run show {ticket} --check {assume.SAME}. " + advice)
        return advice
    if row["phase"] in ("build", "verify"):
        if correction:
            return (f"Check the changed decision privately with sstack assignment {ticket} {project.session_arg(session)}. "
                    "Verify a case where the answers differ.")
        last = row.get("last_verdict") or {}
        if last.get("result") == "fail":
            lookup = next_step.failure_lookup(ticket, last.get("failed_check"))
            return f"The last verification failed. Inspect privately with {lookup} before retrying."
        return "Review the change against the named ticket and verify it before integration."
    return "Inspect the named run and continue its recorded phase only within scope."


def _unselected(ctx: Context, goal: str | None, faults: list[str]) -> tuple[dict, dict, list[dict], bool]:
    selection = {"ticket": None, "reason": "Check project setup."}
    if goal and faults == ["version_mismatch"]:
        # Keep the read-only dependency inventory separate from picking work or routing a host.
        try:
            inventory = scheduler._scan(ctx, goal)
            scope = inventory.scope or {}
            # The scan stops at a held ticket even when it has unfinished prerequisites.
            limited = not scope or not scope.keys().isdisjoint(inventory.holds)
            return scope, inventory.with_waits(selection), inventory.records, limited
        except (FactoryError, OSError, ValueError, LookupError, TypeError, AttributeError, RecursionError):
            pass  # Incompatible queue data must not hide a named run or the setup fault.
    return {}, selection, runs.list_runs(ctx), True


def inspect(ctx: Context, ticket: str | None, session: str | None) -> dict:
    if ticket is not None:
        tickets.validate_id(ticket)
    host = claims.host()
    target = focus.read(ctx, host or session)
    if target and ticket is not None and target != ticket:
        raise FactoryError("focus_conflict", f"This session is focused on {target}. Check the goal before continuing.")
    goal = target or ticket
    runtime, faults = "not_configured", []
    if project.installed_path(ctx).is_file():
        check = setup.diagnose(ctx)
        runtime = "configured" if check["healthy"] else "degraded"
        faults = sorted({fault["code"] for fault in check["faults"]})
    scan = None
    if runtime == "configured":
        if target and host and session == host:
            scan = scheduler._scan(ctx, tickets.validate_id(target))
        scope, selection, records = scheduler.focused_choice(ctx, session, goal, preview_only=True, scan=scan)
    else:
        scope, selection, records, limited = _unselected(ctx, goal, faults)
    head = assignment._head(ctx)
    identity = None if not host and project.unattended(ctx) else session
    active, snapshot = [], None
    draft = None
    correction = False
    intent_cache = {}
    for record in records:
        if goal:
            if record["ticket"] not in scope and record["ticket"] != goal:
                continue
        elif record["phase"] in ("done", "closed"):
            continue
        row = _row(ctx, record, identity, head, intent_cache)
        pr = record["phase"] == "integrate" and pr_tend.pr_of(record)
        selected = record["ticket"] == selection["ticket"]
        if selected and record["phase"] in ("build", "verify") and row["claim"] == "owned" and row["checkout"] == ".":
            draft = record
        if selected and record["phase"] == "integrate" and assume.repeated_answer_check(record):
            correction = True
        if record["phase"] == "integrate" and (pr or selected) and assume.unheld(record, ctx):
            if selected:
                correction = True
        elif pr:
            try:
                if snapshot is None:
                    path = ctx.state.joinpath(*pr_tend.STORE)
                    snapshot = read_json(path) if path.is_file() else {}
                pending = next_step.waits(ctx, record)
                info = pr_tend.recorded_wait(record, snapshot, authority_pending=pending)
                if info:
                    row["attention" if info["reason"].startswith("pr_") else "wait"] = info
                    if pending and info["reason"] != "pr_merged":
                        row["merge_authority_pending"] = True
            except (FactoryError, OSError, AttributeError, TypeError):
                row["wait"] = pr_tend.wait_info(pr_tend.pr_of(record), "unknown")
        active.append(row)
    valid, invalid, reminders = assignment._inventory(ctx)
    view = {"goal": goal, "focus": target, "runtime": runtime, "faults": faults,
            "branch": unmerged.checked_out(ctx) or None, "revision": head,
            "state_root": os.path.relpath(ctx.state, ctx.project),
            "handoffs": valid, "invalid_handoffs": invalid, "runs": active,
            "selection": selection, "after": scope, "cycles": assignment._cycles(scope),
            "missing": assignment.missing(scope, selection),
            "invalid": sorted(name for name, deps in scope.items() if deps is None),
            "notice": "Local snapshot only. Past verdicts are historical. Selection grants no authority. "
                      "Read tickets/ID/ticket.md under state_root privately for the original request."}
    if runtime != "configured" and goal and (limited or view["invalid"] or view["missing"]):
        view["notice"] += " Prerequisites may be incomplete. Check sstack run list privately for other runs."
    targets = reminders.keys() & {goal, selection["ticket"]}
    if reminders and not (goal or selection["ticket"] or records):
        if len(valid) == 1:
            targets = reminders.keys()
        else:
            view["notice"] += " Some handoffs list questions or jobs. Check sstack assignment privately before resuming."
    for name in sorted(targets):
        if not any(row["ticket"] == name and row["local_brief"] == "checkout_unchecked" for row in active):
            view["notice"] += " " + reminders[name]
    view["blocker"] = _blocker(ctx, selection["ticket"], active) or selection.get("checkout_blocker")
    if draft and not view["blocker"] and view["branch"] and draft.get("branch") == view["branch"]:
        try:
            correction = bool(assume.replacement_rulings(ctx, draft))
        except (AttributeError, LookupError, TypeError):
            correction = False  # Incomplete historical entries must not hide the work summary.
    view["action"] = _action(view, correction, identity)
    if not view["blocker"] and (cue := scheduler.goal_review(ctx, goal, selection["ticket"], scope, records)):
        view["action"] = cue + " " + view["action"]
    for row in active:
        if row["ticket"] == selection["ticket"] and not view["blocker"]:
            if row["jobs"]["started_without_exit"]:
                view["action"] = "Check for a result before repeating an outstanding job. " + view["action"]
            if info := row.get("attention") or row.get("wait"):
                view["action"] = info["next"] + " " + view["action"]
    if scan and view["branch"] and not view["blocker"]:
        local = {r["ticket"]: r["owner"] for r in active if r["claim"] == "held_elsewhere"
                 and r["checkout"] == "." and r["branch"] == view["branch"] and not r["question_pending"]
                 and not r["jobs"]["started_without_exit"]}
        if local:
            _, chosen, worker = scheduler.focused_route(ctx, host, target, scan=scan)
            if worker != host and local.get(chosen) == worker:
                view["action"] += (" This host holds the focused run on this branch under another label."
                                   f" Check ownership with sstack assignment {chosen} {project.session_arg(worker)}")
    return view


def saved_detail(ctx: Context) -> str | None:
    """An optional display choice belongs to the user's home, outside either checkout."""
    from factory_cli.intent import _unique_fields

    home = Path(os.environ.get("HOME", ""))
    if not home.is_absolute():
        return None
    try:
        with ExitStack() as stack:
            parent = None
            for part in (home, ".config", "sstack"):
                parent = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                stack.callback(os.close, parent)
                info = os.fstat(parent)
                if info.st_uid != os.geteuid() or info.st_mode & 0o022:
                    return None
            if stat.S_IMODE(info.st_mode) != 0o700:
                return None
            folder = home.resolve(strict=True) / ".config" / "sstack"
            for root in {ctx.project, ctx.state.parent}:
                if any(path.samefile(root) for path in (folder, *folder.parents)):
                    return None
            name = "handoff.json"
            if not stat.S_ISREG(os.stat(name, dir_fd=parent, follow_symlinks=False).st_mode):
                return None
            fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid() or info.st_nlink != 1
                    or stat.S_IMODE(info.st_mode) != 0o600 or info.st_size > 1024):
                return None
            raw = os.read(fd, 1025)
            if len(raw) != info.st_size:
                return None
        doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        if (isinstance(doc, dict) and set(doc) == {"schema", "detail"}
                and type(doc["schema"]) is int and doc["schema"] == 1 and doc["detail"] in ("brief", "detailed")):
            return doc["detail"]
    except (OSError, ValueError, RuntimeError):
        pass
    return None


def brief(view: dict) -> dict:
    """Condense a single work snapshot without deciding which risks a reader should ignore."""
    result = {k: v for k, v in view.items() if k not in ("runs", "branch", "revision") and v not in ([], {})}
    result["runs"] = []
    for run in view["runs"]:
        row = {k: v for k, v in run.items() if k not in ("branch", "checkout", "owner", "lease_until")}
        if not row["question_pending"]:
            del row["question_pending"]
        if row["local_brief"] == "absent":
            del row["local_brief"]
        if not any(row["jobs"].values()):
            del row["jobs"]
        if verdict := row["last_verdict"]:
            row["last_verdict"] = {k: v for k, v in verdict.items() if k not in ("head", "diff_sha256")}
        result["runs"].append(row)
    return result
