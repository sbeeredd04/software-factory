"""`factory begin`: one call before the first edit.

It checks the project, reads status and intent, creates the ticket and the run when
they are missing, claims the run, and advances to the first phase of the lane. The
lane comes from the ask, the lane recorded in the ticket, and the ticket kind. It does not call `factory tier`: the diff
does not exist yet, and an empty diff is not a risk signal.
"""

from __future__ import annotations

import argparse
import re
import shlex
import subprocess
import tempfile
from pathlib import Path

from factory_cli import (
    config, intent, land_approve, preflight, profile, project, queue, runs, seal, setup, setup_commit, status_line, tickets, unmerged,
)
from factory_cli.common import Context, FactoryError, atomic_write, dumps

LANES = ("fast", "full", "high")
_LANE_LINE = re.compile(r"(?im)^[ \t]*lane[ \t]*:[ \t]*(fast|full|high)[ \t]*$")
_SUBSYSTEM = re.compile(r"\bnew (?:subsystem|service|module)\b", re.IGNORECASE)
# A bare ask that opens with a build verb and names no fix adds behaviour: a feature, so the full lane.
_FEATURE = re.compile(r"^\W*(?:please\s+)?(?:add|build|implement|create|introduce)\b"
                      r"(?!\s+(?:\w+\s+){0,2}?(?:tests?|comments?|docs?|logs?|logging)\b)", re.IGNORECASE)
# A fix verb or "bug in": "error handling" or "a bug report form" is a feature, not a fix.
_FIX = re.compile(r"\b(?:fix(?:e[sd]|ing)?|bug\s+in|broken|crash\w*|regression|typo)\b", re.IGNORECASE)
_SHA = re.compile(r"[0-9a-fA-F]{4,64}\Z")
# First phase the agent works in. High stops on plan; the build gate does the rest.
_TARGET = {"fast": "build", "full": "plan", "high": "plan"}
_FORWARD = {
    "ground": ("plan", "build"),
    "intake": ("plan", "build"),
    "plan": ("build",),
}


def infer_lane(
    ask: str, kind: str | None, explicit: str | None, ticket_text: str = "",
) -> tuple[str, str]:
    """Pick fast, full or high from the ask, then the ticket. Never from the diff."""
    if explicit is not None:
        if explicit not in LANES:
            raise FactoryError("invalid_lane", "lane must be fast, full or high")
        return explicit, "named with --lane"
    match = _LANE_LINE.search(ask)
    if match:
        return match.group(1).lower(), "named in the ask"
    match = _LANE_LINE.search(ticket_text)
    if match:
        return match.group(1).lower(), "named in the ticket"
    if kind == "bug":
        return "fast", "ticket kind is bug"
    if kind in ("feature", "refactor", "spike"):
        return "full", f"ticket kind is {kind}"
    if _SUBSYSTEM.search(ask):
        return "full", "the ask adds a new subsystem"
    if kind is None and _FEATURE.search(ask) and not _FIX.search(ask):
        return "full", "the ask adds a feature"
    return "fast", "a specified fix"


def _git(project: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", "-C", str(project), *args], capture_output=True, text=True, check=False,
        )
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc


def _git_ok(project: Path, *args: str) -> str:
    proc = _git(project, *args)
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail}")
    return proc.stdout.strip()


def _ticket_text(ctx: Context, ticket: str) -> str:
    path = tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _write_ticket(ctx: Context, ticket: str, ask: str, lane: str, after: list[str]) -> None:
    """Store the ask as a feature ticket, the architecture default, with the chosen lane in it.

    The kind does not follow the lane: a fast ask is a specified change, not a bug, and
    a bug ticket would demand a reproduction commit. The lane line keeps begin again on
    this lane, since a feature ticket alone would choose full.
    """
    body = _LANE_LINE.sub("", ask).strip()
    path = tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    order = f"after: [{', '.join(after)}]\n" if after else ""
    # Lanes have separate checkout locks but publish to the same ticket directory.
    with tempfile.TemporaryDirectory(dir=path.parent) as folder:
        stage = Path(folder) / tickets.TICKET_FILE
        atomic_write(stage, f"---\nkind: feature\n{order}---\n\n{body}\n\nlane: {lane}\n")
        try:
            path.hardlink_to(stage)
        except FileExistsError as exc:
            raise FactoryError("exists", f"ticket {ticket} appeared during intake. Inspect factory ticket show {ticket}") from exc


def _head(project: Path) -> str:
    sha = _git_ok(project, "rev-parse", "HEAD")
    if not _SHA.fullmatch(sha):
        raise FactoryError("invalid_base", f"HEAD {sha!r} is not a hex commit")
    return sha


def _current_branch(project: Path) -> str | None:
    name = _git_ok(project, "rev-parse", "--abbrev-ref", "HEAD")
    return None if name == "HEAD" else name


def _branch_exists(project: Path, name: str) -> bool:
    return _git(project, "show-ref", "--verify", "--quiet", f"refs/heads/{name}").returncode == 0


def _switch(ctx: Context, to: str, *new: str) -> None:
    """Keep local reviews, uncommitted intent and ticket status across a checkout."""
    reviewed = intent.reviewed_switch(ctx, to)
    if not reviewed and _git(ctx.project, "switch", *new, to).returncode == 0:
        return
    with intent.carried(ctx, to):
        if reviewed and _git(ctx.project, "switch", *new, to).returncode == 0:
            return
        with status_line.carried(ctx.project):
            _git_ok(ctx.project, "switch", *new, to)


def _default_base(ctx: Context, ticket: str, requested: str | None) -> str:
    """HEAD, unless the fast lane left another run's branch checked out: then where that one stands (unmerged.start).
    A shared branch that is behind the remote's starts from the remote's. A branch that --branch names starts at its own
    tip, here or on the remote, wherever HEAD is. A ticket starts from the unmerged work of those it names in `after`
    (unmerged.below); unattended with a remote, it keeps to its own pull request apart from a run it does not name."""
    head = _head(ctx.project)
    if requested:
        return unmerged.branch_tip(ctx, requested) or head
    after = tickets.meta(ctx, ticket)["after"]
    base = unmerged.below(ctx, ticket, after)
    if base == head:
        return head
    branch = _current_branch(ctx.project)
    if not base:
        before = unmerged.on(ctx, ticket, branch)
        if before is None:
            return unmerged.newest(ctx, branch, head)
        apart = project.unattended(ctx) and land_approve.has_remote(ctx) and before["ticket"] not in after
        base = setup_commit.beyond(ctx, unmerged.start(ctx, before, apart), head)
        if before["phase"] != "done" or unmerged.bound(before)[-1:] != [base]:
            return base
    # A named prerequisite and the previous local run can supply the same verified base.
    if (base != head and branch and not land_approve.has_remote(ctx)
            and not _branch_exists(ctx.project, f"factory/{ticket}")):
        return queue.corrected_base(ctx, ticket, base, head)
    return base


def _refuse_carry(ctx: Context, ticket: str, to: str | None) -> None:
    """Refuse to leave another run's branch with loose edits in the tree: git would take them along, and this run would
    answer for work that is not its own. The phase of that run does not tell whose they are: a pass commits nothing.
    Anywhere else the tree is the user's own."""
    here = _current_branch(ctx.project)
    other = None if here and here == to else unmerged.on(ctx, ticket, here)
    loose = seal.loose(ctx) if other else []
    if loose:
        raise FactoryError("uncommitted", f"{here or other['branch']} is the branch of run '{other['ticket']}' and the tree holds uncommitted "
                           f"work: {', '.join(loose[:5])}. Commit it there, or put it away, then factory begin {ticket} again")
    # A draft in the index can differ even when the working tree is identical to HEAD.
    if other and _git(ctx.project, "diff", "--cached", "--quiet", "--", ".", ":(exclude).factory").returncode:
        raise FactoryError("uncommitted", f"Review the staged work on {here} before starting {ticket}. "
                           "Keep the existing index intact.")


def _left_behind(ctx: Context, was_on: str | None, head: str, branch: str, base_sha: str) -> dict | None:
    """The commits of the branch begin was called on whose work the new run does not start from, so nobody takes them
    for held."""
    if was_on in (None, branch) or head == base_sha:
        return None
    count = _git(ctx.project, "rev-list", "--count", f"{base_sha}..{head}").stdout.strip()
    if count in ("", "0") or unmerged.merged(ctx, base_sha, head):
        return None
    return {"branch": was_on, "commits": int(count)}


def _require_pin(ctx: Context, branch: str, tip: str, pin: str) -> None:
    if tip != pin and not unmerged.holds(ctx, tip, pin):
        raise FactoryError("branch_base_mismatch", f"Branch {branch!r} at {tip[:12]} does not contain {pin[:12]}. "
                           f"Review its work or use a fresh --branch with --base-sha {pin}.")


def _onto(ctx: Context, ticket: str, session: str, branch: str, start: str | None, *,
          exact: bool = False, pinned: bool = False) -> None:
    """Put this checkout on branch, cut from start when it is not here: a new one, or one brought back from the remote.
    Where another checkout has it checked out, say where the command works: git would refuse in words of its own."""
    current = _current_branch(ctx.project) == branch
    if not current and unmerged.elsewhere(ctx, branch):
        raise FactoryError("wrong_checkout", f"branch '{branch}', where '{ticket}' is worked, is checked out in another checkout, "
                           f"and git lets no second one have it: run `{unmerged.begin_step(ctx, ticket, session, branch)}`")
    here = current or _branch_exists(ctx.project, branch)
    if here and start and (exact or pinned):
        tip = _git_ok(ctx.project, "rev-parse", f"refs/heads/{branch}")
        if pinned:
            _require_pin(ctx, branch, tip, start)
        elif tip != start:
            raise FactoryError("branch_base_mismatch", f"local branch {branch!r} is at {tip[:12]}, but {ticket} needs "
                               f"{start[:12]}. Leave that branch intact. Use a fresh --branch with --base-sha {start} "
                               "or explicitly choose the existing branch after reviewing its work")
    if current:
        return
    setup_commit.keeps(ctx, f"refs/heads/{branch}" if here else start)
    _switch(ctx, *((branch,) if here else (start, "-c", branch)))


def _take_up(ctx: Context, run: dict, session: str, ask: str) -> None:
    """Put the checkout on the branch of a run that exists, with its ticket in the tree. A run that still takes work is
    refused without either: begin does not guess its lane from an empty ask, nor report it open on a branch that is gone.
    A finished one is only reported."""
    ticket, tip, finished = run["ticket"], unmerged.branch_tip(ctx, run["branch"]), run["phase"] in ("done", "closed")
    if tip:
        _onto(ctx, ticket, session, run["branch"], tip)
    elif not finished:
        unmerged.require_branch(ctx, run)  # gone: it says so, and what can be done
    if finished:
        return
    unmerged.require_ticket(ctx, ticket)
    if not (tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE).is_file() and not ask.strip():
        raise FactoryError("invalid_ask", f"run '{ticket}' has no ticket.md in this tree and no branch holds one; pass the "
                           "director's ask again with --ask")


def _destination(ctx: Context, ticket: str, requested: str | None, base_sha: str,
                 automatic_head: str | None = None) -> tuple[str, bool]:
    """Use the current feature branch, or cut factory/<id> off the base; never reuse another run's branch, nor work on the
    current one while nothing tells whether it is the branch the repository starts from."""
    shared = unmerged._names(ctx)
    current = _current_branch(ctx.project)
    if requested:
        branch = requested
    elif (current and current not in shared and automatic_head in (None, base_sha)
          and unmerged.shared(ctx) and unmerged.on(ctx, ticket, current) is None):
        branch = current
    else:
        branch = f"factory/{ticket}"
    if branch in shared:
        raise FactoryError(
            "invalid_branch",
            f"branch {branch!r} is a protected branch; pass --branch with a feature branch",
        )
    return branch, automatic_head is not None and (branch != current or base_sha != automatic_head)


def _steps(current: str, target: str) -> list[str]:
    """Phases to advance through, or none when the run is already there or parked."""
    if current == target or current in ("parked", "done", "closed", "verify", "integrate", "report"):
        return []
    forward = _FORWARD.get(current, ())
    if target not in forward:
        return []
    return list(forward[: forward.index(target) + 1])


def _guidance(ctx: Context, settings: dict | None = None) -> dict:
    try:
        view = intent.current_view(ctx)
    except FactoryError:
        view = None
    active = view["active"] if view is not None else []
    result = {"principles": sum(1 for entry in active if entry.get("type") == "principle")}
    if settings is not None:
        # A partial list could hide the decision or check that changes the next step.
        snapshot = {}
        if view is not None and len(dumps(view).encode()) <= 2048:
            snapshot["intent"] = view
        try:
            tests = config.lookup(settings, "checks.test")
            if (isinstance(tests, list) and all(isinstance(t, str) for t in tests)
                    and len(dumps(tests).encode()) <= 2048 and not config.unknown_keys(ctx)):
                snapshot["tests"] = tests
        except FactoryError:
            pass  # The lookup can be retried separately without losing the claim.
        result["context"] = snapshot
    if any("adaptation" in entry for entry in active):
        from factory_cli import improvement_proposal

        if advice := improvement_proposal.lessons(active, "workflow"):
            result["workflow_advice"] = advice[-improvement_proposal.WORKFLOW_LIMIT:]
    return result


def begin(
    ctx: Context, ticket: str, session: str, ask: str, lane: str | None,
    branch: str | None, base_sha: str | None, after: list[str] | None = None, *, context: bool = False,
    reply: list[str] | None = None,
) -> dict:
    """Open the run. One JSON object, or FactoryError when the project is not healthy."""
    runs._check_ticket(ticket)
    if not session.strip():
        raise FactoryError("invalid_session", "--session must name the claiming session")
    if reply is not None and (ask or lane is not None or branch is not None or base_sha is not None or after
                              or len(reply) != 2):
        raise FactoryError("invalid_reply", "Give a single --reply ID DECISION for an existing ticket without other changes.")
    if reply is not None and not reply[1].strip():
        raise FactoryError("invalid_answer", "Give the director’s decision.")
    after = after or []
    if any(dep == ticket or not tickets._valid_id(dep) for dep in after):
        raise FactoryError("invalid_after", "pass one valid ticket ID other than the new ticket per --after")
    setup.check_directories(ctx)
    known = (tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE).is_file() or runs.load(ctx, ticket) is not None
    if not ask.strip() and (after or not known):  # a run taken up again has its ticket on its own branch
        if not known and (message := queue.Intake(ctx).attention(ticket)):
            raise FactoryError("queue_hold", message)
        raise FactoryError("invalid_ask", "--ask must carry the director's ask for a new ticket")
    if not project.installed_path(ctx).is_file():
        setup.require_healthy(ctx)  # before the lock, which would be the first file of a .factory/
    given = "".join(f" {name} {shlex.quote(value)}" for name, value in (("--ask", ask), ("--lane", lane)) if value)
    if context:
        given += " --context"
    with runs.checkout(ctx, ticket, session, given, after, branch, base_sha):
        try:
            return _open(ctx, ticket, session, ask, lane, branch, base_sha, after, context, reply)
        except FactoryError as exc:
            if exc.code != "base_config_changed":
                raise
            # A new ask and its prerequisites are already on disk. Replaying --after would fail.
            destination = []
            if run := runs.load(ctx, ticket):
                if run.get("tier") == "high":
                    lane = "high"
                step = (f"Keep run {ticket} and its work on branch {run['branch']!r}. "
                        "After an authorized update brings the current settings and grants to that branch, resume")
            else:
                step = (f"No run started. Check the saved request with factory ticket show {ticket}. "
                        "Use a reviewed base that preserves the required work and current settings and grants.")
                # A fresh local start would select the same older commit again. Keep continuations on their branch.
                if tickets.meta(ctx, ticket).get("review") == "high":
                    lane = "high"
                target = branch or f"factory/{ticket}"
                local = _branch_exists(ctx.project, target)
                fresh = not (branch or base_sha or local or setup_commit.remotes(ctx) or unmerged.follows(ctx, ticket))
                if branch or fresh:
                    destination.extend(["--branch", target])
                if local and branch:
                    if runs.remember_start(ctx, ticket, branch, lane == "high"):
                        lane = "high"
                elif (pending := runs.pending_start(ctx, ticket)) and pending["high"]:
                    lane = "high"
                if local:
                    step += (f" The existing branch {target!r} takes precedence. Reconcile its tip with authorization "
                             "and use that reviewed tip as the base.")
                if base_sha or fresh:
                    step += " If authorized to use that base, replace REVIEWED_SHA with its full commit ID."
                    destination.extend(["--base-sha", "REVIEWED_SHA"])
                step += " Retry by ID"
            retry = ["factory", "begin", ticket, "--session", session]
            if lane:
                retry.extend(["--lane", lane])
            retry.extend(destination)
            raise FactoryError(exc.code, f"{exc.message} {step} with {shlex.join(retry)}") from exc


def _open(
    ctx: Context, ticket: str, session: str, ask: str, lane: str | None,
    branch: str | None, base_sha: str | None, after: list[str], context: bool, reply: list[str] | None = None,
) -> dict:
    """begin, under the checkout's claim lock."""
    if reply is not None and project.unattended(ctx):
        raise FactoryError("attended_only", "Only the director in an attended session can answer.")
    if project.unattended(ctx):
        preflight.require(ctx)  # unattended work starts only after a fresh, passing preflight
    setup.ensure_dirs(ctx)
    setup.require_healthy(ctx)
    intent.recover_switch(ctx)
    if base_sha is not None and not _SHA.fullmatch(base_sha):
        raise FactoryError("invalid_base", "--base-sha must be a hex commit")
    existing = runs.load(ctx, ticket)
    if reply is not None:
        if existing is None:
            raise FactoryError("invalid_reply", "Only an existing parked build can take a reply.")
        unmerged.require_branch(ctx, existing)
        runs.require_reply(ctx, existing, reply[0])
    folder = tickets.ticket_dir(ctx, ticket)
    if after and (existing is not None or (folder / tickets.TICKET_FILE).exists() or folder.is_symlink()
                  or folder.parent.is_symlink() or tickets.lock_path(ctx, ticket).exists() or ticket in queue._intake(ctx)["items"]):
        raise FactoryError("invalid_after", f"--after is for a new ask. Inspect factory ticket show {ticket} before resuming")
    if existing is None:
        meta = queue.require_current(ctx, ticket, session=session, lane=lane)
        setup_commit.require(ctx)
    elif branch not in (None, existing["branch"]):
        raise FactoryError("invalid_branch", f"run '{ticket}' is on branch '{existing['branch']}'; --branch names the branch of "
                           "a new run")
    elif base_sha is not None:
        pin = runs.resolve_base(ctx, base_sha)
        if not pin or pin != runs.resolve_base(ctx, existing["base_sha"]):
            raise FactoryError("branch_base_mismatch", f"Review the recorded base of run '{ticket}' before resuming. "
                               "A resume cannot change its verification range.")
    retry = None if existing else runs.pending_start(ctx, ticket)
    if retry:
        # Only the caller chooses a destination. Never switch on the strength of a saved name.
        if not branch or (branch != retry["branch"] and len(base_sha or "") not in (40, 64)):
            raise FactoryError("invalid_branch", runs.retry_reason(retry))
        if _branch_exists(ctx.project, branch):
            tip = _git_ok(ctx.project, "rev-parse", f"refs/heads/{branch}")
            if base_sha and tip != base_sha:
                raise FactoryError("branch_base_mismatch", f"Review the current tip of {branch!r} before retrying.")
            base_sha = tip
        elif branch == retry["branch"]:
            raise FactoryError("invalid_branch", f"The requested branch {branch!r} is missing. " + runs.retry_reason(retry))
    _refuse_carry(ctx, ticket, existing and existing["branch"])
    origin = None
    if existing is None and not branch:
        origin = _current_branch(ctx.project), _git(ctx.project, "rev-parse", "HEAD").stdout.strip()
    if existing is not None:
        _take_up(ctx, existing, session, ask)  # before the ticket is read: its file may be on the run's branch only
        meta = queue.require_current(ctx, ticket, session=session, lane=lane)
    kind = meta["kind"] if not after and (folder / tickets.TICKET_FILE).is_file() else None
    chosen, reason = infer_lane(ask, kind, lane, _ticket_text(ctx, ticket))
    if retry and retry["high"]:
        chosen, reason = "high", "high review retained from the previous start"
    if meta.get("review") == "high":
        chosen, reason = "high", "ticket requires plan review"
    if reply is not None:
        if chosen != "fast":
            raise FactoryError("invalid_reply", f"Use factory run show {ticket} and follow the full decision path.")
        # A competing owner must stop this reply before refresh or project recipe execution.
        runs.claim(ctx, ticket, session, int(config.load(ctx)["run"]["lease_minutes"]), reply_id=reply[0])
    pinned = existing is None and base_sha is not None
    if pinned:
        pin = runs.resolve_base(ctx, base_sha)
        if not pin:
            raise FactoryError("invalid_base", "Use a commit ID available in this checkout for --base-sha.")
        base_sha = pin
        # A refused start should leave a new --after request replayable. Recheck at checkout after refresh.
        target, _ = _destination(ctx, ticket, branch, pin)
        if tip := unmerged._tip(ctx, f"refs/heads/{target}"):
            _require_pin(ctx, target, tip, pin)
    created_ticket = kind is None and (existing is None or bool(ask.strip()))
    if created_ticket:
        if existing is None:
            queue.require_unused(ctx, ticket)
        _write_ticket(ctx, ticket, ask, chosen, after)
        if after:
            queue.require_current(ctx, ticket, session=session)
    unmerged.refresh(ctx, *([] if existing else [branch or f"factory/{ticket}"]))  # what the server has merged is merged
    goes_on = None
    if existing is None:
        found = (None, None) if branch or base_sha else unmerged.begins(ctx, ticket)
        goes_on = unmerged.pushed(ctx, ticket) if found[0] else None  # asked before the branch is here
        if goes_on and goes_on[:2] == found:
            unmerged.below(ctx, ticket, tickets.meta(ctx, ticket)["after"], continuation=goes_on[1])
        automatic_head = origin[1] if origin and not base_sha else None
        base_sha = base_sha or found[1] or _default_base(ctx, ticket, branch)
        if retry and branch != retry["branch"]:
            # Git also accepts a tag object or a 40-digit prefix in a SHA-256 repository.
            base_sha = base_sha.lower()
            if unmerged._tip(ctx, base_sha) != base_sha:
                raise FactoryError("invalid_base", "Use the full commit ID for --base-sha. " + runs.retry_reason(retry))
        use_branch, exact = _destination(ctx, ticket, branch or found[0], base_sha, automatic_head)
        _onto(ctx, ticket, session, use_branch, base_sha, exact=exact, pinned=pinned)
        record = runs.create(ctx, ticket, use_branch, base_sha, None, retry=retry)
        created_run = True
    else:
        record = existing
        use_branch = record["branch"]
        base_sha = record["base_sha"]
        created_run = False
    recipe = profile.ensure_fresh(ctx)  # on the run's branch: lazy re-prove when an input changed; None without one
    if chosen == "high" and record.get("tier") != "high":
        record = runs.save_tier(
            ctx, ticket, "high", ["lane high: a person approves before build"],
        )
    settings = config.load(ctx)
    if reply is None:
        runs.claim(ctx, ticket, session, int(settings["run"]["lease_minutes"]))
    else:
        unmerged.require_branch(ctx, record)
        record = runs.advance(ctx, ticket, "ground", session, None, None, answer=reply[1], reply_id=reply[0])
    for phase in _steps(record["phase"], _TARGET[chosen]):
        detail = record.get("approved_plan", {}).get("plan") if phase == "build" else None
        record = runs.advance(ctx, ticket, phase, session, detail or f"lane {chosen}", None)
    record = runs.load(ctx, ticket) or record
    approval = (
        record.get("tier") == "high"
        and (record["phase"] in ("plan", "ground", "intake", "parked")
             or (record["phase"] in ("build", "verify", "integrate") and bool(record.get("approved_plan"))))
        and not runs.approved(ctx, record)
    )
    if approval and record["phase"] == "build":
        record = runs.advance(ctx, ticket, "parked", session, "scope changed",
                              "The approved scope changed. Which revised plan should be proposed?")
    result = {
        "lane": chosen,
        "phase": record["phase"],
        "session": session,
        "ticket": ticket,
        "branch": use_branch,
        "base_sha": base_sha,
        "lane_reason": reason,
        "tier": record.get("tier", "low"),
        "approval_required": approval,
        "unattended": project.unattended(ctx),
        **_guidance(ctx, settings if context else None),
        "created_ticket": created_ticket,
        "created_run": created_run,
        "healthy": True,
    }
    if context:
        from factory_cli import assignment

        if reminder := assignment.start_reminder(ctx, record):
            result["context"]["handoff"] = reminder
    if context and not created_run and (jobs := runs.job_note(record)):
        result["context"]["jobs"] = jobs.strip()
    if context and record["phase"] == "integrate" and not approval:
        from factory_cli import next_step

        if correction := next_step.correction(ctx, record, session):
            result["next_step"] = correction
    if retry and retry["branch"] != use_branch:
        result["replaced_branch"] = retry["branch"]
    if created_run and "verify_existing" in meta:
        result.update(verify_existing=True, reason=meta["verify_existing"])
    if recipe is not None:
        result["recipe"] = recipe
    records = runs.list_runs(ctx)
    if context and not created_run and not approval and record["phase"] in ("build", "verify"):
        from factory_cli import retire

        if record["phase"] == "build" and record.get("attempts"):
            last = runs.latest_verification(record).get("detail", {})
            if last.get("verdict") == "fail":
                from factory_cli import improve

                if hint := improve.on_failure(ctx, ticket, last.get("evidence"), records=records):
                    result["improvement"] = hint
        snapshot = result["context"]
        retired = retire.handoff(ticket, records, snapshot.get("intent", {}))
        if retired:
            if len(dumps(retired).encode()) <= 2048:
                snapshot["retired_examples"] = retired
            else:
                snapshot["retired_example_count"] = len(retired)
    builds_on = unmerged.held(ctx, ticket, base_sha, records=records)
    if builds_on:
        result["builds_on"] = builds_on  # verified, not merged yet, and in this tree
    left = _left_behind(ctx, *origin, use_branch, base_sha) if origin else None
    if left:
        result["left_behind"] = left
    if goes_on and goes_on[:2] == found:
        result["goes_on_from"] = goes_on[2]  # commits that were there before this run: verify judges what the run adds
    return result


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    if args.reply and (len(args.reply) != 1 or args.ask is not None):
        raise FactoryError("invalid_reply", "Give exactly one --reply without --ask.")
    return begin(
        ctx, args.ticket, args.session, args.ask or "", args.lane, args.branch, args.base_sha, args.after,
        context=args.context, reply=args.reply[0] if args.reply else None,
    )


def register(sub: argparse._SubParsersAction) -> None:
    """Add `begin ID --session S [--ask TEXT [--after ID]...]`. Without --ask read ticket.md from disk."""
    parser = sub.add_parser("begin", help="open a run on the lane the ask needs and advance to its first phase")
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--ask", help="exact shareable request for the ticket and lane selection. "
                        "Keep personal instructions out of the ticket. Omit for an existing ticket.md.")
    parser.add_argument("--after", action="append", metavar="ID", help="prerequisite for a new --ask, repeat for each ticket")
    parser.add_argument("--reply", action="append", nargs=2, metavar=("ID", "DECISION"),
                        help="answer a fast build question from run show --question on this branch, attended only")
    parser.add_argument("--context", action="store_true", help="include short private intent and test settings for this checkout")
    parser.add_argument("--lane", metavar="LANE", help="fast, full or high; omit to infer from the ask")
    parser.add_argument("--branch", help="run branch; default factory/<id> when on the default branch")
    parser.add_argument("--base-sha", help="base commit; default HEAD, or the tip of the branch --branch names")
    parser.set_defaults(func=_handle)
