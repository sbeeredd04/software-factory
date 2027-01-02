"""Which command comes next for a run: one answer, for the resume note, factory strike, factory next and the Stop hook.

It names only what the kernel takes from the session that asks, in the run's present state. So it asks the same functions
that would refuse: who holds the run (claims), which checkout has its branch (unmerged), whether a struck line waits for a
pass (assume), whether the pass covers the tree (binding), who may merge (waits) and how a verified run ends (ending).
"""

from __future__ import annotations

import subprocess
from collections import Counter
from collections.abc import Callable

from factory_cli import assume, authority, binding, claims, ending, land_approve, project, runs, setup_commit, unmerged
from factory_cli.common import Context, FactoryError


def parks(record: dict) -> bool:
    """Whether factory ask can park the run in its phase: verify is left by its verdict only."""
    return record["phase"] != "verify" and "parked" in runs.TRANSITIONS.get(record["phase"], ())


def waits(ctx: Context, record: dict, *, branches: Callable[[Context], setup_commit.Branches] | None = None) -> bool:
    """Verified, and the merge is the director's: no command of a session takes the run on. A struck line does."""
    if not authority.merge_ready(record) or assume.unheld(record, ctx):
        return False
    try:
        tips = (branches or setup_commit.branches)(ctx)
        return not land_approve.cleared(ctx, record, tips)
    except FactoryError:
        return True  # an unreadable authority.toml clears nothing


def session_arg(ctx: Context, record: dict, host: str) -> str:
    """The option for the run this host claimed, using its worker label if known."""
    lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"])
    return project.session_arg(claims.label(lock, host) or host)


def _receipt_only(ctx: Context, record: dict, here: bool) -> bool:
    """A local integration branch already contains this lane's verified patch."""
    if ending.step(ctx, record) != ending.LAND:
        return False
    head = unmerged._tip(ctx, f"refs/heads/{record['branch']}")
    if not head or not land_approve.contained(ctx, head, unmerged.into(ctx)[0]) or unmerged.holds(ctx, record["base_sha"], head):
        return False
    try:
        binding.check(ctx, record, head, already_merged=True)
        if here:
            binding.check(ctx, record, already_merged=True)
    except FactoryError:
        return False
    return True


def _covered(ctx: Context, record: dict, here: bool) -> bool:
    """Shared definitions are visible before switching. Only the lane can tell us about its working tree."""
    try:
        if here:
            binding.check(ctx, record)
        else:
            binding.require_rules(ctx, record["ticket"], binding.latest(record) or {}, replay=record)
    except (binding.UnreadableHistory, binding.DroppedReaders):
        if _receipt_only(ctx, record, here):
            return True
        raise
    except FactoryError as exc:
        if exc.code == "unbound_verdict":
            return _receipt_only(ctx, record, here)
        if exc.code == "patch_changed":
            return False
        raise
    return True


def correction(ctx: Context, record: dict, session: str) -> str:
    """A resumed pass may need rework. Leave clearance to finish to the normal checks."""
    if not assume.unheld(record, ctx):
        return assume.review_hint(record) if assume.repeated_answer_check(record) else ""
    action = (f"check {ctx.prog} intent show. Resolve missing or conflicting decisions before editing. "
              "Keep the phase and test a case where the rules differ")
    return ", then ".join(_work(ctx, record, session, here=True, action=action))


def check_summary(detail: dict) -> tuple[Counter, str | None]:
    """Only a single known kernel failure can narrow a private lookup."""
    results, failed = Counter(), set()
    evidence = detail.get("evidence")
    if not isinstance(evidence, list):
        return results, None
    for item in evidence:
        value = item.get("result") if isinstance(item, dict) else None
        results[value if value in ("pass", "fail", "error", "skipped", "inconclusive") else "unknown"] += 1
        if value == "fail":
            label = item.get("check")
            failed.add(label if label in ("test", "lint", "change-test", assume.SAME, assume.UNTESTED) else None)
    if (detail.get("verdict") == "fail" and detail.get("kernel_checks") is True and len(failed) == 1
            and not results["unknown"] and not results["error"]):
        return results, failed.pop()
    return results, None


def failure_lookup(ticket: str, label: str | None) -> str:
    return f"sstack run show {ticket}" + (f" --check {label}" if label else "")


def _work(ctx: Context, record: dict, session: str | None, here: bool, *,
          action: str | None = None, renew: bool = False, owner_here: bool = False) -> list[str]:
    """What the phase asks for, once the session holds the run. here: its branch is checked out in this checkout."""
    ticket, phase = record["ticket"], record["phase"]

    def before_close() -> str:
        pending = runs.before_close(record)
        if pending and renew:
            return f"{ctx.prog} run claim {ticket} {project.session_arg(session)}, then {pending}"
        return pending

    if action is None:
        action = assume.rework(ctx, record, "hold what the director ruled")
    verify = f"{ctx.prog} verify {ticket} {project.session_arg(session)}"
    rework = [f"{action} on its branch {record.get('branch')}", verify] if action else []
    later = [f"in phase build {rework[0]}", verify] if rework else []
    if phase == "parked":
        if record.get("plan_request"):
            return [f"{ctx.prog} run show {ticket}",
                    "keep it parked until the director settles the plan. Use --approve-plan with plan_request.id "
                    "only in an attended session after explicit approval of the entire current plan"]
        return [f"{ctx.prog} run advance {ticket} ground {project.session_arg(session)} --answer \"<the director's answer>\"",
                unmerged.begin_step(ctx, ticket, session, record.get("branch")), *later]
    if phase not in ("build", "verify", "integrate"):
        return [f"{ctx.prog} run show {ticket}", f"go on with phase {phase}", *later]
    if phase == "integrate" and rework and not assume.unheld(record) and _receipt_only(ctx, record, here):
        return [f"{before_close()}record the existing merge with {ending.command(ctx, record, session)}",
                "track the changed decision in a follow-up ticket"]
    if record.get("approved_plan") and not here:
        return ["check approval_required from begin on the run's branch before editing"]
    if phase == "integrate" and not here and not ctx.lane:
        advice = assume.after_switch(ctx, record, rework=bool(rework))
        if advice and not unmerged.elsewhere(ctx, record["branch"]):
            if advice == "verify" and not _receipt_only(ctx, record, here):
                return [f"check {ctx.prog} intent show on the run branch and test a case where the rules differ", verify]
            return [f"check {ctx.prog} intent show on the run branch before editing",
                    f"{ctx.prog} next --ticket {ticket} {project.session_arg(session)}"]
    if (phase == "build" or rework) and record.get("approved_plan") and not runs.approved(ctx, record):
        return ["revisit the changed scope before editing", verify]
    if rework:
        return rework
    if phase in ("build", "verify"):
        steps = ["finish the change", verify] if phase == "build" else [verify]
        if not owner_here:
            return steps
        try:
            changed = assume.replacement_rulings(ctx, record)
        except (AttributeError, LookupError, TypeError):
            return [f"inspect the incomplete history privately with sstack run show {ticket}", *steps]
        if changed:
            return [f"review the changed decision privately with sstack assignment {ticket} {project.session_arg(session)}",
                    "test a case where the answers differ", verify]
        detail = runs.latest_verification(record).get("detail", {})
        if phase == "build" and detail.get("verdict") == "fail":
            _, label = check_summary(detail)
            steps.insert(0, f"inspect the saved failure privately with {failure_lookup(ticket, label)}")
        return steps
    from factory_cli import seal

    steps = [hint] if (hint := assume.review_hint(record)) else []
    try:
        dirty = here and seal.loose(ctx)
        covered = _covered(ctx, record, here)
    except binding.DroppedReaders as exc:
        covered = False
        verify = f"{exc.before_verify} {verify}"
    except (FactoryError, OSError, subprocess.CalledProcessError):
        return [*steps, "cannot compare the last pass with this checkout. Preserve edits and resolve the read error "
                f"before running {ctx.prog} next --ticket {ticket} {project.session_arg(session)}"]
    if covered and assume.repeated_answer_check(record) and not _receipt_only(ctx, record, here):
        return steps
    if dirty:
        if covered:
            steps.append(f"{ending.COMMIT} ({ending.PRESERVE})")
        else:
            steps.append("preserve unrelated edits in place and use a clean checkout for the ticket if any remain")
    steps.append(before_close() + ending.command(ctx, record, session) if covered else verify)
    return steps


def step(ctx: Context, record: dict, session: str | None = None, me: str | None = None, *,
         review: Callable[[], str] | None = None) -> str:
    """The commands that take an open or a parked run on, in their order, as a sentence goes on after a colon. ctx: the
    checkout the session works in. me: the Claude Code session that asks; session: what it passes where it holds no claim."""
    return candidate(ctx, record, session, me, review=review) or f"it waits at merge-ready for merge authority; run {ctx.prog} next"


def candidate(ctx: Context, record: dict, session: str | None, me: str | None, *,
              review: Callable[[], str] | None = None) -> str | None:
    """A fresh merge wait vetoes the selection, including when the waker asks."""
    ticket = record["ticket"]
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    known = claims.label(lock, me) or session
    value = known or me
    live = lock is not None and not claims.expired(lock)
    mine = lock is not None and (claims.usable(lock, known, str(ctx.project.resolve()), ctx.lane, me) if known else live)
    if live and not mine:
        return (f"another session holds it until {lock['lease_until']}; if that was this one before /clear, from then on {ctx.prog} "
                f"run claim {ticket} {project.session_arg(value)} takes it over, and until then only {ctx.prog} run show {ticket} works")
    if waits(ctx, record):
        return None
    here = unmerged.checked_out(ctx) == record.get("branch")
    first = []
    if not here and (record["phase"] != "parked" or record.get("plan_request")):
        first = [unmerged.begin_step(ctx, ticket, value, record.get("branch"))]  # it claims, and puts the branch in the tree
    elif not mine:
        first = [f"{ctx.prog} run claim {ticket} {project.session_arg(value)}"]
    owner_here = bool(here and live and mine and known and lock.get("worktree") == str(ctx.project.resolve())
                      and (me or not project.unattended(ctx)))
    work = _work(ctx, record, value, here, renew=here and mine and not live, owner_here=owner_here)
    action = ", then ".join([*first, *work])
    if owner_here and review and record["phase"] in ("build", "verify", "integrate"):
        if cue := review():
            return f"{cue} {action}"
    return action
