"""Which command comes next for a run: one answer, for the resume note, factory strike, factory next and the Stop hook.

It names only what the kernel takes from the session that asks, in the run's present state. So it asks the same functions
that would refuse: who holds the run (claims), which checkout has its branch (unmerged), whether a struck line waits for a
pass (assume), whether the pass covers the tree (binding), who may merge (waits) and how a verified run ends (ending).
"""

from __future__ import annotations

import shlex

from factory_cli import assume, authority, binding, claims, ending, land_approve, runs, unmerged
from factory_cli.common import Context, FactoryError


def parks(record: dict) -> bool:
    """Whether factory ask can park the run in its phase: verify is left by its verdict only."""
    return record["phase"] != "verify" and "parked" in runs.TRANSITIONS.get(record["phase"], ())


def waits(ctx: Context, record: dict) -> bool:
    """Verified, and the merge is the director's: no command of a session takes the run on. A struck line does."""
    if not authority.merge_ready(record) or assume.unheld(record):
        return False
    try:
        return not land_approve.cleared(ctx, record, unmerged.into(ctx)[0])
    except FactoryError:
        return True  # an unreadable authority.toml clears nothing


def name(ctx: Context, record: dict, session: str | None, me: str | None) -> str:
    """The --session value for this run, as a shell reads it: the name me claimed it under, else session."""
    known = claims.label(claims.read_lock(runs.runs_dir(ctx), record["ticket"]), me) or session
    return shlex.quote(known) if known else "<session>"


def _covered(ctx: Context, record: dict, here: bool) -> bool:
    """Shared definitions are visible before switching. Only the lane can tell us about its working tree."""
    try:
        if here:
            binding.check(ctx, record)
        else:
            binding.require_rules(ctx, record["ticket"], binding.latest(record) or {})
    except FactoryError as exc:
        if exc.code == "unbound_verdict" and ending.step(ctx, record) == ending.LAND:
            head = unmerged._tip(ctx, f"refs/heads/{record['branch']}")
            if land_approve.contained(ctx, head, unmerged.into(ctx)[0]):
                # The change is already in the integration branch. Only its receipt can be recorded.
                try:
                    binding.check(ctx, record, None if here else head, already_merged=True)
                except FactoryError:
                    return False
                return True
        return exc.code not in ("patch_changed", "unbound_verdict")
    return True


def _work(ctx: Context, record: dict, session: str, here: bool) -> list[str]:
    """What the phase asks for, once the session holds the run. here: its branch is checked out in this checkout."""
    ticket, phase, rules = record["ticket"], record["phase"], "; ".join(assume.unheld(record))
    verify = f"factory verify {ticket} --session {session}"
    rework = [f"hold what the director ruled ({rules}) on its branch {record.get('branch')}, commit", verify] if rules else []
    later = [f"in phase build {rework[0]}", verify] if rules else []
    if phase == "parked":
        if record.get("plan_request"):
            return [f"factory run show {ticket}",
                    "keep it parked until the director settles the plan. Use --approve-plan with plan_request.id "
                    "only in an attended session after explicit approval of the entire current plan"]
        return [f"factory run advance {ticket} ground --session {session} --answer \"<the director's answer>\"",
                unmerged.begin_step(ctx, ticket, session, record.get("branch")), *later]
    if phase not in ("build", "verify", "integrate"):
        return [f"factory run show {ticket}", f"go on with phase {phase}", *later]
    if record.get("approved_plan") and not here:
        return ["check approval_required from begin on the run's branch before editing"]
    if (phase == "build" or rework) and record.get("approved_plan") and not runs.approved(ctx, record):
        return ["revisit the changed scope before editing", verify]
    if rework or phase == "verify":
        return rework or [verify]
    if phase == "build":
        return ["finish the change, commit it", verify]
    from factory_cli import seal

    if not _covered(ctx, record, here):
        return ["commit any pending edits"] * (here and bool(seal.loose(ctx))) + [verify]
    return ["commit the verified change"] * (here and bool(seal.loose(ctx))) + [ending.command(ctx, record, session)]


def step(ctx: Context, record: dict, session: str | None = None, me: str | None = None) -> str:
    """The commands that take an open or a parked run on, in their order, as a sentence goes on after a colon. ctx: the
    checkout the session works in. me: the Claude Code session that asks; session: what it passes where it holds no claim."""
    ticket, lock, value = record["ticket"], claims.read_lock(runs.runs_dir(ctx), record["ticket"]), name(ctx, record, session, me)
    known = claims.label(lock, me) or session
    live = lock is not None and not claims.expired(lock)
    mine = lock is not None and (claims.usable(lock, known, str(ctx.project.resolve()), ctx.lane, me) if known else live)
    if live and not mine:
        return (f"another session holds it until {lock['lease_until']}; if that was this one before /clear, from then on factory "
                f"run claim {ticket} --session {value} takes it over, and until then only factory run show {ticket} works")
    if waits(ctx, record):
        return "it waits at merge-ready for merge authority; run factory next"
    here = unmerged.checked_out(ctx) == record.get("branch")
    first = []
    if not here and (record["phase"] != "parked" or record.get("plan_request")):
        first = [unmerged.begin_step(ctx, ticket, value, record.get("branch"))]  # it claims, and puts the branch in the tree
    elif not mine:
        first = [f"factory run claim {ticket} --session {value}"]
    return ", then ".join([*first, *_work(ctx, record, value, here)])
