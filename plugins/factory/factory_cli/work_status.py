"""Local work at a glance. No ticket text, job output, patch capture or grant of authority."""
from __future__ import annotations

from collections import Counter
import os

from factory_cli import assignment, assume, claims, focus, next as scheduler, next_step, pr_tend, progress, project, runs, setup, setup_commit, tickets, unmerged
from factory_cli.common import Context, FactoryError, read_json


def _last_verdict(record: dict) -> dict | None:
    for entry in reversed(record.get("history") or []):
        detail = entry.get("detail") or {}
        if entry.get("event") in ("verdict", "rerun") and isinstance(detail, dict) and detail.get("verdict"):
            binding = detail.get("binding") or {}
            values = (item.get("result") for item in detail.get("evidence") or [])
            results = Counter(value if value in ("pass", "fail", "error", "skipped", "inconclusive") else "unknown"
                              for value in values)
            return {"result": detail["verdict"], "at": entry.get("at"), "head": binding.get("head"),
                    "diff_sha256": binding.get("diff_sha256"), "checks": dict(results)}
    return None


def _brief(ctx: Context, record: dict, head: str | None) -> str:
    """Detect a changed record without snapshotting or certifying the working tree."""
    ticket = record["ticket"]
    try:
        local = assignment._load(assignment._cache(ctx, ticket), ticket, private=True)
        if not local:
            return "absent"
        shared = assignment._load(ctx.project / assignment.PORTABLE / (ticket + ".json"), ticket)
        if local["revision"] != head or (assignment._changes(shared, local) and not assignment._reviewed(local, shared)):
            return "stale"
        if local["evidence"] != assignment._evidence(ctx, record, progress.observations(ctx, record), shared):
            return "stale"
        return "checkout_unchecked"
    except (OSError, FactoryError):
        return "unreadable"


def _row(ctx: Context, record: dict, session: str | None, head: str | None) -> dict:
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
    jobs = runs.job_summary(record)
    return {"ticket": ticket, "phase": record["phase"], "branch": record.get("branch"),
            "checkout": os.path.relpath(path, ctx.project) if path else None,
            "claim": state, "owner": owner, "lease_until": (lock or {}).get("lease_until"),
            "local_brief": _brief(ctx, record, head),
            "last_verdict": _last_verdict(record), "question_pending": bool(record.get("question")),
            "jobs": {"started_without_exit": jobs["active"], "latest_exit": jobs["latest"]}}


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


def _action(view: dict) -> str:
    if view["runtime"] != "configured":
        return "Inspect setup with sstack doctor before taking work."
    if view["blocker"] == "no_session":
        return "Confirm the unattended host session before taking work."
    if view["blocker"] == "checkout_in_use":
        return "Another worker holds this checkout. Wait or use a separate authorized checkout."
    if view["blocker"]:
        return "Review the Git or setup blocker separately before starting. Confirm permission for any setup commit."
    ticket = view["selection"]["ticket"]
    if not ticket:
        for row in view["runs"]:
            if row["question_pending"]:
                return f"Wait for a decision from the director on {row['ticket']}. Inspect it privately with sstack run show {row['ticket']}."
        waits = [r["wait"] for r in view["runs"] if r.get("wait")]
        if waits:
            return min(waits, key=lambda w: w["owner"] == "github")["next"]
        return "Check the selection reason and any pending question. No work selected."
    row = next((r for r in view["runs"] if r["ticket"] == ticket), None)
    if row is None:
        if view["selection"].get("needs_examples"):
            return "Confirm scope, then use sstack begin ID --session S if authorized. Freeze examples before editing."
        return "Confirm scope and inspect frozen examples before creating a run."
    if row["jobs"]["started_without_exit"]:
        return "Check the outstanding job receipts before repeating any work."
    if row["claim"] in ("live", "held_elsewhere"):
        return "Confirm the live owner before continuing."
    if row["branch"] != view["branch"] or (row["claim"] == "owned" and row["checkout"] != "."):
        return "Locate the run branch in its checkout and check the claim there."
    if row["claim"] != "owned":
        return "Review the named assignment and recover a claim before continuing."
    if row["phase"] == "integrate":
        return "Recheck the patch, reviews and approvals before integration."
    if row["phase"] in ("build", "verify"):
        return "Review the change against the named ticket and verify it before integration."
    return "Inspect the named run and continue its recorded phase only within scope."


def inspect(ctx: Context, ticket: str | None, session: str | None) -> dict:
    if ticket is not None:
        tickets.validate_id(ticket)
    target = focus.read(ctx, claims.host() or session)
    if target and ticket is not None and target != ticket:
        raise FactoryError("focus_conflict", f"This session is focused on {target}. Check the goal before continuing.")
    goal = target or ticket
    runtime, faults = "not_configured", []
    if project.installed_path(ctx).is_file():
        check = setup.diagnose(ctx)
        runtime = "configured" if check["healthy"] else "degraded"
        faults = sorted({fault["code"] for fault in check["faults"]})
    scope = scheduler.focused_tickets(ctx, goal) if goal and runtime == "configured" else {}
    selection = (scheduler.preview(ctx, session, goal) if runtime == "configured"
                 else {"ticket": None, "reason": "Check project setup."})
    head = assignment._head(ctx)
    identity = None if not claims.host() and project.unattended(ctx) else session
    active, snapshot = [], None
    for record in runs.list_runs(ctx):
        if goal:
            if record["ticket"] not in scope and record["ticket"] != goal:
                continue
        elif record["phase"] in ("done", "closed"):
            continue
        row = _row(ctx, record, identity, head)
        if record["phase"] == "integrate" and pr_tend.pr_of(record) and not assume.unheld(record):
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
    valid, invalid = assignment._inventory(ctx)
    view = {"goal": goal, "focus": target, "runtime": runtime, "faults": faults,
            "branch": unmerged.checked_out(ctx) or None, "revision": head,
            "state_root": os.path.relpath(ctx.state, ctx.project),
            "handoffs": valid, "invalid_handoffs": invalid, "runs": active,
            "selection": selection, "after": scope, "cycles": assignment._cycles(scope),
            "missing": sorted({dep for deps in scope.values() for dep in deps or [] if dep not in scope}),
            "invalid": sorted(name for name, deps in scope.items() if deps is None),
            "notice": "Local snapshot only. Past verdicts are historical. Selection grants no authority. "
                      "Read tickets/ID/ticket.md under state_root privately for the original request."}
    view["blocker"] = _blocker(ctx, selection["ticket"], active)
    view["action"] = _action(view)
    for row in active:
        if row["ticket"] == selection["ticket"] and not view["blocker"]:
            if info := row.get("attention") or row.get("wait"):
                view["action"] = info["next"] + " " + view["action"]
    return view
