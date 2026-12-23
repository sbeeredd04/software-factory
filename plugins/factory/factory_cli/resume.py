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
  waker relaunch): phase, branch, attempts, last verdict, claim state and the next command, with
  the session's real id and --remote for a remote-only run in integrate. A run that stands in the
  main checkout gets one too, whoever claimed it: it names the command that takes it over, and from when.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from factory_cli import authority, claims, continuation, project, runs, secret_paths, unmerged, untracked
from factory_cli.common import Context, FactoryError, event_text


def mine(ctx: Context, host: str, cwd: str | None, adopt: bool = False) -> list[tuple[dict, Path | None]]:
    """Open runs this session works on, each with its lane, live claim or not. With adopt (an unattended
    session's notes), also runs whose unattended claim expired: a session the waker relaunched has a new
    host id, and the dead launch's claims are what it resumes."""
    here = Path(cwd).resolve() if cwd else None
    main = continuation._main_checkout(ctx)
    found = []
    for record in runs.list_runs(ctx):
        if record.get("phase") not in continuation.OPEN:
            continue
        lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"]) or {}
        checkouts = continuation._worktrees(ctx, {str(record.get("branch"))}) if record.get("branch") else []
        lanes = [lane for lane in checkouts if lane.resolve() != main]
        inside = [lane for lane in lanes if here is not None and continuation._inside(here, [lane], main)]
        owns = bool(host) and lock.get("host_session") == host
        owns = owns or (adopt and lock.get("unattended") is True and claims.expired(lock))
        if owns and not lanes:  # the fast lane works in the main checkout, on the run's branch
            lanes = [lane for lane in checkouts if lane.resolve() == main]
        if inside or owns:
            found.append((record, (inside or lanes or [None])[0]))
    return found


def _last_verdict(record: dict) -> str:
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == "verdict":
            return str((entry.get("detail") or {}).get("verdict", "none"))
    return "none"


def note(ctx: Context, record: dict, host: str | None = None, lane: Path | None = None, own: bool = True) -> str:
    """One resume note; <session> becomes the --session value of host when that is known. The step it names is one the kernel takes from the
    session host in lane. own: the session is known to work on the run."""
    from factory_cli import land_approve  # land_approve imports modules that import this one

    ticket, phase = record["ticket"], record["phase"]
    remote = " --remote" if land_approve.remote_only(ctx, ticket) else ""
    # land merges a lane or tends a pull request; anywhere else it refuses, and seal ends the run
    lands = (runs.lane_run(ctx, record) and unmerged.lands(ctx)) or (remote and land_approve.has_remote(ctx))
    lock = claims.read_lock(runs.runs_dir(ctx), ticket)
    live = lock is not None and not claims.expired(lock)
    label = lock["session"] if lock and host and lock.get("host_session") == host else host  # what it was claimed under
    steps = {"build": f"finish the change, commit it, then factory verify {ticket} --session <session>",
             "verify": f"factory verify {ticket} --session <session>",
             "integrate": f"factory land {ticket} --session <session>{remote}" if lands else f"factory seal {ticket} --session <session>"}
    step = steps.get(phase, f"factory run show {ticket}, then go on with phase {phase}")
    if phase == "integrate" and authority.merge_ready(record):
        step = "it waits at merge-ready for merge authority; run factory next"
    if not live:
        step = f"factory run claim {ticket} --session <session> (it takes over the expired claim), then {step}"
    elif host and not claims.usable(lock, label, str(lane.resolve()) if lane else None,
                                    lane is not None and lane.resolve() != continuation._main_checkout(ctx), host):
        step = (f"another session holds it until {lock['lease_until']}; if that was this one before /clear, from then on factory "
                f"run claim {ticket} --session <session> takes it over, and until then only factory run show {ticket} works")
    if not own:
        step = f"only if this session is to go on with it, {step}"
    text = (f"{'Resume' if own else 'Open'} run {ticket}: phase {phase}, branch {record.get('branch')}, attempts {record.get('attempts', 0)}/"
            f"{(record.get('budget') or {}).get('max_attempts')}, last verdict {_last_verdict(record)}, "
            f"claim {'live' if live else 'expired'}; next: {step}.")
    return text.replace("<session>", label) if label else text


def notes(ctx: Context, host: str, cwd: str | None) -> str:
    """The notes of the runs the session works on, and of one that stands in the main checkout it was started in: after
    /clear or a later start nothing tells whether that is its own."""
    found = mine(ctx, host, cwd, bool(host) and project.unattended(ctx, host))
    known, here = [record["ticket"] for record, _lane in found], None if ctx.lane else unmerged.checked_out(ctx)
    said = [note(ctx, record, host or None, lane) for record, lane in found]
    said += [note(ctx, record, host or None, own=False) for record in runs.list_runs(ctx)
             if here and record.get("branch") == here and record.get("phase") in continuation.OPEN and record["ticket"] not in known]
    return " ".join(said)


def _git(lane: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(lane), *args], capture_output=True, text=True, errors="replace")


IN_PROGRESS = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")


def _staged(lane: Path) -> list[str]:
    """Staged paths, NUL-separated so no name is quoted or escaped (core.quotePath)."""
    out = _git(lane, "diff", "--cached", "--name-only", "--no-renames", "-z").stdout
    return [name for name in out.split("\0") if name]


def _in_progress(lane: Path) -> str | None:
    """A merge, rebase, cherry-pick or revert under way in the lane (a worktree has its own git dir)."""
    for name in IN_PROGRESS:
        found = _git(lane, "rev-parse", "--git-path", name).stdout.strip()
        if found and (lane / found).exists():
            return name
    return None


def checkpoint(ctx: Context, record: dict, lane: Path, session: str | None) -> dict:
    """Commit the lane's edits outside .factory/ as a wip commit; never skips commit hooks.
    Secret file names (secret_paths) are unstaged first and logged, never committed. A lane in the
    middle of a merge, rebase, cherry-pick or revert is left alone: committing would conclude it with
    whatever conflict markers it holds."""
    ticket = record["ticket"]
    state = _in_progress(lane)
    if state:
        if session:
            runs.log_event(ctx, ticket, session, "checkpoint_skipped_in_progress", {"state": state})
        return {"ticket": ticket, "committed": False, "commit": None, "skipped_in_progress": state}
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
    done = _git(lane, "commit", "-q", "-m", f"wip({ticket}): checkpoint at {record['phase']}",
                "-m", f"Factory-Resume: {note(ctx, record)}")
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
