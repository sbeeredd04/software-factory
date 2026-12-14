"""Stop hook turn control (DE1, AUTOPILOT-DESIGN 5): when to continue a turn instead of stopping.

Checked after the background-task rule of stop_hook.py. Block the stop while:
1. the turn ends on a question and a claimed run below tier high is open (config
   autopilot.block_questions, decision D10 pending, default on): the agent records an
   assumption with `factory assume` and goes on;
2. a claimed run is unparked in build, verify or integrate (not merge-ready);
3. unattended, and `factory next` returns a ticket, or the queue holds a new workable ticket.

Block cap (hooks reference: after 8 consecutive continuations the platform overrides the block,
and the count resets each time Claude calls a tool). On a Stop with `stop_hook_active` the hook
blocks again only when the project changed since its last block (run records, queue state, and
HEAD and status of every worktree, lanes included), so it never blocks on a condition that cannot
resolve, and a chain of blocks without tool calls cannot form: the platform cap stays a backstop
and is never relied on. Untested against a live session; the cap tests of AUTOPILOT-DESIGN 3.3
run only in the isolated runner.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from factory_cli import authority, claims, config, next as next_mod, project, queue, runs
from factory_cli.common import Context, read_json, write_json

ACTIVE = ("build", "verify", "integrate")
OPEN = ("ground", "intake", "plan", "build", "verify", "integrate")
_TRAIL = " \t*_`)\"'"


def ends_on_question(message: object) -> bool:
    """True when the last non-empty line of the message ends with a question mark."""
    lines = [line.strip() for line in str(message or "").splitlines() if line.strip()]
    return bool(lines) and lines[-1].rstrip(_TRAIL).endswith("?")


def claimed(ctx: Context) -> list[dict]:
    """Open runs with a live claim, any session: the Stop event's session id is not the factory's."""
    found = []
    for record in runs.list_runs(ctx):
        lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"])
        if record.get("phase") in OPEN and lock is not None and not claims.expired(lock):
            found.append(record)
    return found


def _queue_work(ctx: Context) -> str | None:
    folder = ctx.project / str((config.load(ctx).get("queue") or {}).get("dir", "backlog"))
    if not folder.is_dir():
        return None
    new = [item["id"] for item, verdict in queue.pull(ctx)["items"] if verdict["class"] == "workable"]
    return new[0] if new else None


def reason(ctx: Context, event: dict) -> str | None:
    """The continuation reason, or None to allow the stop."""
    cfg = config.load(ctx).get("autopilot") or {}
    held = claimed(ctx)
    if held and cfg.get("block_questions", True) is True and ends_on_question(event.get("last_assistant_message")):
        low = [r for r in held if r.get("tier", "low") != "high"]
        if not low:
            return None  # every open run is high tier: the director is asked
        else:
            ticket = low[0]["ticket"]
            return (f"Run {ticket} is open at tier {low[0].get('tier', 'low')}, so do not end the turn on a question. "
                    f"Pick the answer you would recommend, record it with `factory assume {ticket} --session "
                    "<session> --text \"<the assumption>\"`, list it in the report, and continue. Only a class-I "
                    "action (factory authority show) is asked: park with a question rendered by factory ask.")
    active = [r for r in held if r["phase"] in ACTIVE and not authority.merge_ready(r)]
    if active:
        run = active[0]
        return (f"Run {run['ticket']} is claimed and in {run['phase']}; continue it with the loop "
                f"(factory run show {run['ticket']}), or park it with a five-line ask from factory ask.")
    if not project.unattended(ctx):
        return None
    picked = next_mod.pick(ctx)
    if picked["ticket"]:
        return f"Unattended and ticket {picked['ticket']} is workable: run factory next --session <session> and work it."
    fresh = _queue_work(ctx)
    if fresh:
        return f"Unattended and the queue has a new workable ticket ({fresh}): run factory queue sync, then factory next."
    return None


def _worktrees(ctx: Context) -> list[Path]:
    out = subprocess.run(["git", "-C", str(ctx.project), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, check=False).stdout
    found = [Path(line[len("worktree "):]) for line in out.splitlines() if line.startswith("worktree ")]
    return found or [ctx.project]


def _tree_state(digest: "hashlib._Hash", where: Path) -> None:
    head = subprocess.run(["git", "-C", str(where), "rev-parse", "HEAD"], capture_output=True, check=False)
    status = subprocess.run(["git", "-C", str(where), "status", "--porcelain", "-z", "--untracked-files=all"],
                            capture_output=True, check=False)
    digest.update(f"{where}\n".encode() + head.stdout + status.stdout)
    for entry in status.stdout.decode(errors="replace").split("\0"):
        path = where / entry[3:]
        if len(entry) > 3 and path.is_file():  # an edit to an already-changed file moves its size or mtime
            stat = path.stat()
            digest.update(f"{entry[3:]}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())


def fingerprint(ctx: Context) -> str:
    """Changes when the agent did work: run records, queue state, or any worktree's HEAD or status."""
    digest = hashlib.sha256()
    for folder in (runs.runs_dir(ctx), ctx.state / "queue"):
        if folder.is_dir():
            for path in sorted(folder.glob("*.json")):
                stat = path.stat()
                digest.update(f"{path.name}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())
    for where in _worktrees(ctx):
        _tree_state(digest, where)
    return digest.hexdigest()


def decide(ctx: Context, event: dict) -> str | None:
    """reason() gated by stop_hook_active and progress since this session's last block."""
    why = reason(ctx, event)
    path = ctx.state / "cache" / "stop.json"
    store = read_json(path) if path.is_file() else {"schema": 1, "sessions": {}}
    session = str(event.get("session_id") or "unknown")
    if why is None:
        if store["sessions"].pop(session, None) is not None:
            write_json(path, store)
        return None
    mark = fingerprint(ctx)
    previous = store["sessions"].get(session)
    if event.get("stop_hook_active") and previous is not None and previous.get("fingerprint") == mark:
        return None  # no progress since the last block: blocking again would not resolve it
    store["sessions"][session] = {"fingerprint": mark}
    write_json(path, store)
    return why
