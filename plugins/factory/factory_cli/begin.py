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
from pathlib import Path

from factory_cli import (
    config, intent, land_approve, preflight, profile, project, queue, runs, seal, setup, setup_commit, status_line, tickets, unmerged,
)
from factory_cli.common import Context, FactoryError, atomic_write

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


def _kind(ctx: Context, ticket: str) -> str | None:
    """The ticket's kind, or None when the ticket file does not exist yet.

    `tickets.meta` defaults a missing file to feature. Begin must not treat a new
    ask as a feature or every specified fix would take the full lane.
    """
    path = tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE
    if not path.is_file():
        return None
    return tickets.meta(ctx, ticket)["kind"]


def _ticket_text(ctx: Context, ticket: str) -> str:
    path = tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _write_ticket(ctx: Context, ticket: str, ask: str, lane: str) -> None:
    """Store the ask as a feature ticket, the architecture default, with the chosen lane in it.

    The kind does not follow the lane: a fast ask is a specified change, not a bug, and
    a bug ticket would demand a reproduction commit. The lane line keeps begin again on
    this lane, since a feature ticket alone would choose full.
    """
    body = _LANE_LINE.sub("", ask).strip()
    path = tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, f"---\nkind: feature\n---\n\n{body}\n\nlane: {lane}\n")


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
    """Check out the branch `to`, or with -c NAME cut that one from the commit `to`, and take along what the kernel wrote and no
    commit has yet: intent entries and the status lines of tickets."""
    if _git(ctx.project, "switch", *new, to).returncode != 0:
        with intent.carried(ctx, to), status_line.carried(ctx.project):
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
    named = unmerged.below(ctx, ticket, after)
    if named:
        return named
    branch = _current_branch(ctx.project)
    before = unmerged.on(ctx, ticket, branch)
    if before is None:
        return unmerged.newest(ctx, branch, head)
    apart = project.unattended(ctx) and land_approve.has_remote(ctx) and before["ticket"] not in after
    base = setup_commit.beyond(ctx, unmerged.start(ctx, before, apart), head)
    if (base != head and before["phase"] == "done" and unmerged.bound(before)[-1:] == [base]
            and branch and not land_approve.has_remote(ctx) and not _branch_exists(ctx.project, f"factory/{ticket}")):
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


def _left_behind(ctx: Context, was_on: str | None, head: str, branch: str, base_sha: str) -> dict | None:
    """The commits of the branch begin was called on whose work the new run does not start from, so nobody takes them
    for held."""
    count = _git(ctx.project, "rev-list", "--count", f"{base_sha}..{head}").stdout.strip()
    if was_on in (None, branch) or count in ("", "0") or unmerged.merged(ctx, base_sha, head):
        return None
    return {"branch": was_on, "commits": int(count)}


def _onto(ctx: Context, ticket: str, session: str, branch: str, start: str | None) -> None:
    """Put this checkout on branch, cut from start when it is not here: a new one, or one brought back from the remote.
    Where another checkout has it checked out, say where the command works: git would refuse in words of its own."""
    if _current_branch(ctx.project) == branch:
        return
    if unmerged.elsewhere(ctx, branch):
        raise FactoryError("wrong_checkout", f"branch '{branch}', where '{ticket}' is worked, is checked out in another checkout, "
                           f"and git lets no second one have it: run `{unmerged.begin_step(ctx, ticket, session, branch)}`")
    here = _branch_exists(ctx.project, branch)
    setup_commit.keeps(ctx, branch if here else start)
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
    if _kind(ctx, ticket) is None and not ask.strip():
        raise FactoryError("invalid_ask", f"run '{ticket}' has no ticket.md in this tree and no branch holds one; pass the "
                           "director's ask again with --ask")


def _ensure_branch(ctx: Context, ticket: str, session: str, requested: str | None, base_sha: str) -> str:
    """Use the current feature branch, or cut factory/<id> off the base; never reuse another run's branch, nor work on the
    current one while nothing tells whether it is the branch the repository starts from."""
    shared = unmerged._names(ctx)
    current = _current_branch(ctx.project)
    if requested:
        branch = requested
    elif current and current not in shared and unmerged.shared(ctx) and unmerged.on(ctx, ticket, current) is None:
        branch = current
    else:
        branch = f"factory/{ticket}"
    if branch in shared:
        raise FactoryError(
            "invalid_branch",
            f"branch {branch!r} is a protected branch; pass --branch with a feature branch",
        )
    _onto(ctx, ticket, session, branch, base_sha)
    return branch


def _steps(current: str, target: str) -> list[str]:
    """Phases to advance through, or none when the run is already there or parked."""
    if current == target or current in ("parked", "done", "closed", "verify", "integrate", "report"):
        return []
    forward = _FORWARD.get(current, ())
    if target not in forward:
        return []
    return list(forward[: forward.index(target) + 1])


def _guidance(ctx: Context) -> dict:
    try:
        active, _pending = intent.current(intent.read_entries(ctx))
    except FactoryError:
        active = []
    result = {"principles": sum(1 for entry in active if entry.get("type") == "principle")}
    if any("adaptation" in entry for entry in active):
        from factory_cli import improvement_proposal

        if advice := improvement_proposal.lessons(active, "workflow"):
            result["workflow_advice"] = advice[-improvement_proposal.WORKFLOW_LIMIT:]
    return result


def begin(
    ctx: Context, ticket: str, session: str, ask: str, lane: str | None,
    branch: str | None, base_sha: str | None,
) -> dict:
    """Open the run. One JSON object, or FactoryError when the project is not healthy."""
    runs._check_ticket(ticket)
    if not session.strip():
        raise FactoryError("invalid_session", "--session must name the claiming session")
    setup.check_directories(ctx)
    known = (tickets.ticket_dir(ctx, ticket) / tickets.TICKET_FILE).is_file() or runs.load(ctx, ticket) is not None
    if not ask.strip() and not known:  # a run taken up again has its ticket on its own branch
        raise FactoryError("invalid_ask", "--ask must carry the director's ask when the ticket has no ticket.md")
    if not project.installed_path(ctx).is_file():
        setup.require_healthy(ctx)  # before the lock, which would be the first file of a .factory/
    given = "".join(f" {name} {shlex.quote(value)}" for name, value in (("--ask", ask), ("--lane", lane)) if value)
    with runs.checkout(ctx, ticket, session, given):  # before any branch switch: the checkout may be another session's
        return _open(ctx, ticket, session, ask, lane, branch, base_sha)


def _open(
    ctx: Context, ticket: str, session: str, ask: str, lane: str | None,
    branch: str | None, base_sha: str | None,
) -> dict:
    """begin, under the checkout's claim lock."""
    if project.unattended(ctx):
        preflight.require(ctx)  # unattended work starts only after a fresh, passing preflight
    setup.ensure_dirs(ctx)
    setup.require_healthy(ctx)
    if base_sha is not None and not _SHA.fullmatch(base_sha):
        raise FactoryError("invalid_base", "--base-sha must be a hex commit")
    existing = runs.load(ctx, ticket)
    if existing is None:
        queue.require_current(ctx, ticket)
        setup_commit.require(ctx)
    elif branch not in (None, existing["branch"]):
        raise FactoryError("invalid_branch", f"run '{ticket}' is on branch '{existing['branch']}'; --branch names the branch of "
                           "a new run")
    _refuse_carry(ctx, ticket, existing and existing["branch"])
    was_on, head = _current_branch(ctx.project), _git(ctx.project, "rev-parse", "HEAD").stdout.strip()
    if existing is not None:
        _take_up(ctx, existing, session, ask)  # before the ticket is read: its file may be on the run's branch only
        queue.require_current(ctx, ticket)
    kind = _kind(ctx, ticket)
    chosen, reason = infer_lane(ask, kind, lane, _ticket_text(ctx, ticket))
    created_ticket = kind is None and (existing is None or bool(ask.strip()))
    if created_ticket:
        _write_ticket(ctx, ticket, ask, chosen)
    unmerged.refresh(ctx, *([] if existing else [branch or f"factory/{ticket}"]))  # what the server has merged is merged
    goes_on = None
    if existing is None:
        found = (None, None) if branch or base_sha else unmerged.begins(ctx, ticket)
        goes_on = unmerged.pushed(ctx, ticket) if found[0] else None  # asked before the branch is here
        base_sha = base_sha or found[1] or _default_base(ctx, ticket, branch)
        use_branch = _ensure_branch(ctx, ticket, session, branch or found[0], base_sha)
        record = runs.create(ctx, ticket, use_branch, base_sha, None)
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
    minutes = int(config.load(ctx)["run"]["lease_minutes"])
    runs.claim(ctx, ticket, session, minutes)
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
        **_guidance(ctx),
        "created_ticket": created_ticket,
        "created_run": created_run,
        "healthy": True,
    }
    if recipe is not None:
        result["recipe"] = recipe
    builds_on = unmerged.held(ctx, ticket, base_sha)
    if builds_on:
        result["builds_on"] = builds_on  # verified, not merged yet, and in this tree
    left = _left_behind(ctx, was_on, head, use_branch, base_sha) if created_run and not branch else None  # --branch: chosen
    if left:
        result["left_behind"] = left
    if goes_on and goes_on[:2] == found:
        result["goes_on_from"] = goes_on[2]  # commits that were there before this run: verify judges what the run adds
    return result


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    return begin(
        ctx, args.ticket, args.session, args.ask or "", args.lane, args.branch, args.base_sha,
    )


def register(sub: argparse._SubParsersAction) -> None:
    """Add `begin ID --session S [--ask TEXT]`. Without --ask the ticket's ticket.md is read from disk."""
    parser = sub.add_parser("begin", help="open a run on the lane the ask needs and advance to its first phase")
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--ask", help="the director's ask, used to choose the lane; omit for a ticket that "
                        "has ticket.md, whose text is read from disk and never passed on a command line")
    parser.add_argument("--lane", metavar="LANE", help="fast, full or high; omit to infer from the ask")
    parser.add_argument("--branch", help="run branch; default factory/<id> when on the default branch")
    parser.add_argument("--base-sha", help="base commit; default HEAD, or the tip of the branch --branch names")
    parser.set_defaults(func=_handle)
