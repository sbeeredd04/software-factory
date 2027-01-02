"""Crash durability (DE7, DE8, AUTOPILOT-DESIGN 5): checkpoints and resume notes.

A session can die mid-phase (killed, crashed, compacted). The kernel's writes are atomic, so the
run record is either the old or the new one, and a dead session's claim expires and can be taken
over. What remains is the lane's uncommitted work and the agent's sense of where it was:

- `factory checkpoint ID --session S`, in the run's lane, commits the lane's edits outside
  .factory/ as `wip(ID): checkpoint at PHASE` with a resume note, and logs a `checkpoint` event.
  Unattended, the Stop hook and the PreCompact hook (`checkpoint --hook`) do this for the runs
  the session owns, including the main checkout when the fast lane has it on the run's branch;
  attended sessions keep their edits as they are. Commit hooks run as usual. A killed session
  fires no hook, so the edits since its last Stop or PreCompact checkpoint (at most one turn) are
  lost.
- The SessionStart hook (`status --hook`) and `checkpoint --hook` add one resume note per open
  run the session works on (by its claim's host session, or by working inside the run's lane even
  after its claim expired, and, unattended, any run whose unattended claim expired, as after a
  waker relaunch): phase, branch, attempts, last verdict, claim state and the next command
  (next_step.py), with the name its claim was made under. A run that stands in the
  main checkout gets one too, whoever claimed it: it names the command that takes it over, and from when.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

from factory_cli import claims, continuation, focus, intent, next_step, project, queue, runs, secret_paths, unmerged, untracked
from factory_cli.common import Context, FactoryError, event_text, git_names


def mine(ctx: Context, host: str, cwd: str | None, adopt: bool = False, *,
         records: list[dict] | None = None) -> list[tuple[dict, Path | None]]:
    """Open runs this session works on, each with its lane, live claim or not. With adopt (an unattended
    session's notes), also runs whose unattended claim expired: a session the waker relaunched has a new
    host id, and the dead launch's claims are what it resumes."""
    here = Path(cwd).resolve() if cwd else None
    if records is None:
        records = runs.list_runs(ctx)
    main, by_branch = continuation._checkout_index(ctx)
    found = []
    for record in records:
        if record.get("phase") not in continuation.OPEN:
            continue
        lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"]) or {}
        checkouts = by_branch.get(str(record["branch"]), ()) if record.get("branch") else ()
        lanes = [lane for lane in checkouts if lane.resolve() != main]
        inside = [lane for lane in lanes if here is not None and continuation._inside(here, [lane], main)]
        owns = bool(host) and lock.get("host_session") == host
        owns = owns or (adopt and lock.get("unattended") is True and claims.expired(lock))
        if owns and not lanes:  # the fast lane works in the main checkout, on the run's branch
            lanes = [lane for lane in checkouts if lane.resolve() == main]
        if inside or owns:
            found.append((record, (inside or lanes or [None])[0]))
    return found


def note(ctx: Context, record: dict, host: str | None = None, own: bool = True,
         holds: dict[str, str] | None = None, *, review: Callable[[], str] | None = None) -> str:
    """One resume note, for the session host that works in ctx. own: the session is known to work on the run."""
    ticket = record["ticket"]
    try:
        if holds is None:  # a standalone WIP checkpoint
            holds = queue.holds(ctx, ticket=ticket)
    except (FactoryError, OSError, ValueError):
        return f"Queue unreadable for run {ticket}. Recover the queue before resuming." + runs.job_note(record)
    if ticket in holds:
        return (f"Queue hold for run {ticket}. Compare factory queue pull with factory queue show before resuming."
                + runs.job_note(record))
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    claim = "released" if lock is None else "expired" if claims.expired(lock) else "live"
    verdict = runs.latest_verification(record).get("detail", {}).get("verdict", "none")
    step = next_step.step(ctx, record, host, host, review=review)
    if not own:
        step = f"only if this session is to go on with it, {step}"
    hint = ""
    if (ctx.state / "cache" / "assignments" / f"{ticket}.json").is_file():
        hint = f" Review sstack assignment {ticket} for the remaining work and protected outcomes."
    return (f"{'Resume' if own else 'Open'} run {ticket}: phase {record['phase']}, branch {record.get('branch')}, attempts "
            f"{record.get('attempts', 0)}/{(record.get('budget') or {}).get('max_attempts')}, last verdict {verdict}, "
            f"claim {claim}; next: {step}." + runs.job_note(record) + hint)


def notes(ctx: Context, host: str, cwd: str | None) -> str:
    """The notes of the runs the session works on, and of one that stands in the main checkout it was started in: after
    /clear or a later start nothing tells whether that is its own."""
    records = runs.list_runs(ctx)
    adopt = bool(host) and project.unattended(ctx, host)
    found = [record for record, _ in mine(ctx, host, cwd, adopt, records=records)]
    known = {record["ticket"] for record in found}
    here = None if ctx.lane else unmerged.checked_out(ctx)
    from factory_cli import next as next_mod

    found += [record for record in records
              if here and record.get("branch") == here and record.get("phase") in continuation.OPEN and record["ticket"] not in known]
    try:
        target = focus.read(ctx, host)
    except (FactoryError, OSError, ValueError):
        return "Session focus is unreadable. Recover the assignment before selecting more work."
    try:
        selection = queue.selection(ctx) if target or found else ({}, set())
        allowed, session = None, host
        if target:
            scan = next_mod._scan(ctx, target, selection, records=records)
            allowed, _, session = next_mod.focused_route(ctx, host, target, scan=scan, resume_selection=selection)
    except (FactoryError, OSError, ValueError):
        return "Session queue is unreadable. Recover the assignment before selecting more work."
    said = []
    for record in found:
        if allowed is not None and record["ticket"] not in allowed:
            said.append(f"Outside this assignment, preserve run {record['ticket']} for handoff.")
            continue
        if allowed is not None and allowed[record["ticket"]] != []:
            said.append(f"Run {record['ticket']} has unresolved prerequisites. Check the focused queue."
                        + runs.job_note(record))
            continue
        own = record["ticket"] in known
        place = continuation.where(ctx, record, cwd) if own else ctx
        review = None
        if own and target and record["ticket"] != target:
            review = partial(next_mod.goal_review, place, target, record["ticket"], allowed, records)
        said.append(note(place, record, host or None, own=own, holds=selection[0], review=review))
    if target:
        said.append(f"Stay on goal {target} and its unfinished prerequisites. Run factory next --ticket {target} "
                    f"{project.session_arg(session)}. If none is ready, report the reason and stop.")
    return " ".join(said)


def _git(lane: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(lane), *args], capture_output=True, text=True, errors="replace")


IN_PROGRESS = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")


def _staged(lane: Path) -> list[str]:
    """Staged paths, in the whole repository: the commit takes all of them."""
    return git_names(lane, "diff", "--cached", "--name-only", "--no-renames", "-z")


def _in_progress(lane: Path) -> str | None:
    """A merge, rebase, cherry-pick or revert under way in the lane (a worktree has its own git dir)."""
    args = [arg for name in IN_PROGRESS for arg in ("--git-path", name)]
    found = subprocess.run(["git", "-C", str(lane), "rev-parse", *args], capture_output=True, check=True)
    # Each line repeats the same directory. Its name may itself contain a marker and a newline.
    paths = os.fsdecode(found.stdout)
    suffixes = [f"/{name}\n" for name in IN_PROGRESS]
    width = (len(paths) - sum(map(len, suffixes))) // len(suffixes)
    folder = paths[:width]
    if width <= 0 or paths != "".join(folder + end for end in suffixes) or not (lane / folder).is_dir():
        raise ValueError("Unexpected Git marker paths")
    for name in IN_PROGRESS:
        try:
            (lane / folder / name).lstat()
        except FileNotFoundError:
            continue
        return name
    return None


def checkpoint(ctx: Context, record: dict, lane: Path, session: str | None) -> dict:
    """Commit the lane's edits outside .factory/ as a wip commit; never skips commit hooks.
    Leave partially staged edits for their owner to resolve before staging anything.
    Secret file names (secret_paths) are unstaged first and logged, never committed. A lane in the
    middle of a merge, rebase, cherry-pick or revert is left alone: committing would conclude it with
    whatever conflict markers it holds."""
    ticket = record["ticket"]

    def blocked() -> dict | None:
        if (lane / intent.SWITCH_RECORD).exists():
            reason = "An intent switch is pending. Resume with sstack begin before checkpointing this checkout."
        else:
            branch = _git(lane, "branch", "--show-current")
            if branch.returncode == 0 and record.get("branch") and branch.stdout.strip() == record["branch"]:
                return None
            reason = "Cannot confirm the run's branch. Check the checkout before resuming."
        return {"ticket": ticket, "committed": False, "commit": None, "error": reason}

    try:
        state = _in_progress(lane)
    except (subprocess.CalledProcessError, OSError, ValueError):
        return {"ticket": ticket, "committed": False, "commit": None,
                "error": "Checkpoint skipped. Cannot inspect Git operations in this checkout."}
    if state:
        if session:
            runs.log_event(ctx, ticket, session, "checkpoint_skipped_in_progress", {"state": state})
        return {"ticket": ticket, "committed": False, "commit": None, "skipped_in_progress": state}
    if refused := blocked():
        return refused
    # A normal status can lock and refresh the index even if we decline the checkpoint.
    status = subprocess.run(["git", "-C", str(lane), "--no-optional-locks", "status", "--porcelain",
                             "--no-renames", "--untracked-files=all", "-z"], capture_output=True)
    if status.returncode:
        return {"ticket": ticket, "committed": False, "commit": None,
                "error": "Checkpoint skipped. Cannot inspect staged and unstaged edits."}
    # A staged deletion followed by a new draft has two status entries (D and ??).
    entries = [(row[:2], row[3:]) for row in status.stdout.split(b"\0") if row]
    staged = {name for state, name in entries if state[:1] not in b" ?"}
    if any(name in staged and state[1:] != b" " for state, name in entries):
        return {"ticket": ticket, "committed": False, "commit": None, "skipped_partial": True,
                "error": "Checkpoint skipped. Review staged and unstaged edits to the same path before retrying."}
    try:
        untracked.stage(lane)
    except subprocess.CalledProcessError as exc:
        _git(lane, "reset", "-q")
        return {"ticket": ticket, "committed": False, "commit": None,
                "error": f"git cannot stage the lane: {exc.stderr.decode('utf-8', 'replace').strip()}"}
    skipped = secret_paths.secrets_in(_staged(lane))
    if skipped:
        _git(lane, "--literal-pathspecs", "reset", "-q", "--", *skipped)
        if secret_paths.secrets_in(_staged(lane)):  # fail closed: commit nothing
            _git(lane, "reset", "-q")
            return {"ticket": ticket, "committed": False, "commit": None, "skipped_secret": skipped,
                    "error": "could not unstage the secret files; nothing was committed"}
        if session:
            runs.log_event(ctx, ticket, session, "checkpoint_skipped_secret", {"paths": skipped[:20]})
    if _git(lane, "diff", "--cached", "--quiet").returncode == 0:
        return {"ticket": ticket, "committed": False, "commit": None, "skipped_secret": skipped}
    files = _staged(lane)
    message = note(replace(ctx, project=lane, home=ctx.home or ctx.project), record)
    if refused := blocked():
        return refused
    done = _git(lane, "commit", "-q", "-m", f"wip({ticket}): checkpoint at {record['phase']}",
                "-m", f"Factory-Resume: {message}")
    if done.returncode != 0:
        _git(lane, "reset", "-q")
        return {"ticket": ticket, "committed": False, "commit": None, "error": (done.stderr or done.stdout).strip()}
    head = _git(lane, "rev-parse", "HEAD").stdout.strip()
    if session:
        runs.log_event(ctx, ticket, session, "checkpoint", {"commit": head, "phase": record["phase"], "files": files[:20]})
    return {"ticket": ticket, "committed": True, "commit": head, "skipped_secret": skipped}


def _claim_session(ctx: Context, ticket: str) -> str | None:
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    return str(lock["session"]) if lock and not claims.expired(lock) and lock.get("session") else None


def at_hook(ctx: Context, event: dict) -> list[dict]:
    """Unattended: checkpoint every run the session works on."""
    host = str(event.get("session_id") or "")
    if not ctx.state.is_dir() or not project.unattended(ctx, host):
        return []
    return [checkpoint(ctx, record, lane, _claim_session(ctx, record["ticket"]))
            for record, lane in mine(ctx, host, event.get("cwd")) if lane is not None]


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    if args.hook:
        try:
            event = json.loads(event_text() or "{}")
        except ValueError:
            event = {}
        event = event if isinstance(event, dict) else {}
        made = at_hook(ctx, event)
        return {"checkpoints": made, "resume": notes(ctx, str(event.get("session_id") or ""), event.get("cwd"))}
    if not (args.ticket and args.session):
        raise FactoryError("usage", "checkpoint needs ID --session S, or --hook")
    runs._check_session(ctx, args.ticket, args.session)
    record = runs.load(ctx, args.ticket)
    if record is None or record.get("branch") != _git(ctx.project, "branch", "--show-current").stdout.strip():
        raise FactoryError("wrong_branch", f"run factory checkpoint in the lane on run {args.ticket}'s branch")
    return checkpoint(ctx, record, ctx.project, args.session)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `checkpoint ID --session S` and `checkpoint --hook`."""
    parser = sub.add_parser("checkpoint", help="commit a run's lane edits as a wip commit with a resume note")
    parser.add_argument("ticket", nargs="?", help="ticket id")
    parser.add_argument("--session", help="the claiming session id")
    parser.add_argument("--hook", action="store_true", help="PreCompact hook: checkpoint (unattended) and print resume notes")
    parser.set_defaults(func=_handle)
