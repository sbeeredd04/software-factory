"""Stop hook turn control (DE1, AUTOPILOT-DESIGN 5): when to continue a turn instead of stopping.

Checked after the background-task rule of stop_hook.py. Only runs this session owns count: a claim
records the claiming command's CLAUDE_CODE_SESSION_ID as host_session, and the Stop event's
session_id must equal it. A claim with no host_session (made outside Claude Code) belongs to no
session, so a person working beside an agent is never held by the agent's claims. Block the stop:
1. unattended, when the turn ends on a question and autopilot.block_questions is on (D10 pending,
   default on), unless every owned run is high tier: the agent records an assumption with
   `factory assume` and goes on;
2. while an owned run is unparked in build, verify or integrate (not merge-ready); attended, not when the turn ends on a
   question or lists numbered choices and the run has changed nothing yet: the agent asked before its first edit and
   waits for the director;
3. unattended, when `factory next` returns a ticket or the queue holds a new workable ticket.
The session id changes on /clear and may differ after --continue, so a session working inside a
claimed run's lane (the claim's worktree, or a worktree on the run's branch) also owns it; the
main checkout never counts, so a person working there is not held. A session that owns a run
only that way and is not marked unattended (a person's, or an attended agent's after /clear) is
held at most once per turn, told that an autopilot run owns the lane.

Block cap (hooks reference: after 8 consecutive continuations the platform overrides the block,
and the count resets each time Claude calls a tool). On a Stop with `stop_hook_active` the hook
blocks again only when this session's work changed since its last block (its owned run records
and their lane worktrees outside .factory/, so the hook's own cache write is no progress; unattended, also the queue state and the main checkout), so it never
blocks on a condition that cannot resolve and never relies on the platform cap. Untested against
a live session; the cap tests of AUTOPILOT-DESIGN 3.3 run only in the isolated runner.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import unicodedata
from dataclasses import replace
from pathlib import Path

from factory_cli import authority, claims, config, next as next_mod, project, queue, runs, trailers, untracked
from factory_cli.common import Context, read_json, write_json

ACTIVE = ("build", "verify", "integrate")
OPEN = ("ground", "intake", "plan", "build", "verify", "integrate")
# A line that opens with a number and the mark of a list, whatever dresses it up: "1. a", "**2)** b", "| 3 | c |"; not "1.5 is".
_NUMBERED = re.compile(r"^[^\w\n]*\d+ ?[-.:)\]|*`、．）](?!\d)", re.MULTILINE)

# Brackets that close the text, whatever dresses them up: "(yes/no)", "**[y/N]**", "（はい）".
_ASIDE = re.compile(r"[(\[（［【][^()\[\]（）［］【】]*[)\]）］】][\W_]*\Z")


def ends_on_question(message: object) -> bool:
    """True when a question mark, of any script, stands after the last word. Brackets at the end, "(yes/no)", are an aside to
    the question, and a rule line holds no word."""
    text = str(message or "")
    while text:
        for char in reversed(text):
            if "QUESTION MARK" in unicodedata.name(char, ""):
                return True
            if char.isalnum():
                break
        less = _ASIDE.sub("", text)
        text = less if less != text else ""
    return False


def waits(message: object) -> bool:
    """True when the turn leaves a choice to the person: it ends on a question, or lists numbered choices to strike, as the
    line a session starts with asks (project.SAY_BACK)."""
    return ends_on_question(message) or bool(_NUMBERED.search(str(message or "")))


def _main_checkout(ctx: Context) -> Path:
    out = subprocess.run(["git", "-C", str(ctx.project), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, check=False).stdout
    first = out.splitlines()[0] if out else ""
    return Path(first[len("worktree "):]).resolve() if first.startswith("worktree ") else ctx.project.resolve()


def _inside(cwd: Path, places: list[Path], main: Path) -> bool:
    """cwd is in one of places, the main checkout never counting (a person works there)."""
    for place in (p.resolve() for p in places):
        if place != main and (cwd == place or place in cwd.parents):
            return True
    return False


def owned(ctx: Context, host: str, cwd: str | None = None) -> list[dict]:
    """Open runs with a live claim this session owns: made from the Claude Code session `host`,
    or, after /clear or --continue changed the id, the session works inside the run's lane."""
    found, main = [], None
    here = Path(cwd).resolve() if cwd else None
    for record in runs.list_runs(ctx):
        lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"])
        if record.get("phase") not in OPEN or lock is None or claims.expired(lock):
            continue
        mine = bool(host) and lock.get("host_session") == host
        if not mine and here is not None:
            main = main or _main_checkout(ctx)
            places = [Path(lock["worktree"])] if isinstance(lock.get("worktree"), str) else []
            places += _worktrees(ctx, {str(record["branch"])}) if record.get("branch") else []
            mine = _inside(here, places, main)
        if mine:
            found.append(record)
    return found


def _host_owns(ctx: Context, record: dict, host: str) -> bool:
    lock = claims.read_lock(runs.runs_dir(ctx), record["ticket"]) or {}
    return bool(host) and lock.get("host_session") == host


def _queue_work(ctx: Context) -> str | None:
    folder = ctx.project / str((config.load(ctx).get("queue") or {}).get("dir", "backlog"))
    if not folder.is_dir():
        return None
    new = [item["id"] for item, verdict in queue.pull(ctx)["items"] if verdict["class"] == "workable"]
    return new[0] if new else None


def _untouched(ctx: Context, record: dict) -> bool:
    """True when nothing outside .factory/ differs from the run's base, or only what differed when the run was created.
    What the tests leave behind is no difference: an agent that looks before it asks runs them."""
    tree = next(iter(_worktrees(ctx, {str(record.get("branch"))})), ctx.project)
    created = next(iter(record.get("history") or []), {})
    now = trailers.patch_digest(replace(ctx, project=tree), str(record.get("base_sha")), less=untracked.NOT_MADE)
    return now != trailers.UNKNOWN and now in (trailers.EMPTY, runs._detail(created).get("found"))


def reason(ctx: Context, event: dict) -> str | None:
    """The continuation reason, or None to allow the stop."""
    cfg = config.load(ctx).get("autopilot") or {}
    held = owned(ctx, str(event.get("session_id") or ""), event.get("cwd"))
    alone = project.unattended(ctx, str(event.get("session_id") or ""))
    if alone and cfg.get("block_questions", True) is True and ends_on_question(event.get("last_assistant_message")):
        low = [r for r in held if r.get("tier", "low") != "high"]
        if held and not low:
            return None  # every owned run is high tier: the director is asked
        ticket = low[0]["ticket"] if low else "<id>"
        return (f"Unattended, so do not end the turn on a question. Pick the answer you would recommend, record "
                f"it with `factory assume {ticket} --session <session> <<'TEXT'` (the words on the next line), list it "
                "in the report, and continue; new scope, an intent mismatch or a spec contradiction takes the narrowest "
                "reading. Park only for a class-I action (factory authority show), a high-tier run or a principle "
                "conflict, with a question rendered by factory ask.")
    active = [r for r in held if r["phase"] in ACTIVE and not authority.merge_ready(r)]
    host = str(event.get("session_id") or "")
    claimed = [r for r in active if _host_owns(ctx, r, host)]
    if claimed and not alone and waits(event.get("last_assistant_message")) and all(
            _untouched(ctx, record) for record in claimed):
        return None  # asked before the first edit: the answer is the director's
    if claimed or (active and alone):
        run = (claimed or active)[0]
        return (f"Run {run['ticket']} is claimed and in {run['phase']}; continue it with the loop "
                f"(factory run show {run['ticket']}), or park it: `factory ask --ticket {run['ticket']} --session <session> "
                "--action ... --cost ... --risk ... --default ... --yes-no ...` records the park.")
    if active:  # held only by working in the lane, and not marked: a person's session, at most once a turn
        if event.get("stop_hook_active"):
            return None
        run = active[0]
        return (f"An autopilot run owns this lane: run {run['ticket']} is in {run['phase']}. If this session is "
                f"that run's agent, pick it up with factory run show {run['ticket']}; if not, stop here and "
                "leave the lane to it.")
    if not alone:
        return None
    picked = next_mod.pick(ctx)
    if picked["ticket"]:
        return f"Unattended and ticket {picked['ticket']} is workable: run factory next --session <session> and work it."
    fresh = _queue_work(ctx)
    if fresh:
        return f"Unattended and the queue has a new workable ticket ({fresh}): run factory queue sync, then factory next."
    return None


def _worktrees(ctx: Context, branches: set[str]) -> list[Path]:
    """The worktrees that have one of branches checked out."""
    out = subprocess.run(["git", "-C", str(ctx.project), "worktree", "list", "--porcelain"],
                         capture_output=True, text=True, check=False).stdout
    found = []
    for block in out.split("\n\n"):
        lines = block.splitlines()
        if lines and lines[0].startswith("worktree ") and any(f"branch refs/heads/{b}" in lines for b in branches):
            found.append(Path(lines[0][len("worktree "):]))
    return found


def _tree_state(digest: "hashlib._Hash", where: Path) -> None:
    head = subprocess.run(["git", "-C", str(where), "rev-parse", "HEAD"], capture_output=True, check=False)
    status = subprocess.run(["git", "-C", str(where), "status", "--porcelain", "-z", "--untracked-files=all"],
                            capture_output=True, check=False)
    entries = [e for e in status.stdout.decode(errors="replace").split("\0") if not e[3:].startswith(".factory/")]
    digest.update(f"{where}\n".encode() + head.stdout + "\0".join(entries).encode())  # .factory/: not the work
    for entry in entries:
        path = where / entry[3:]
        if len(entry) > 3 and path.is_file():  # an edit to an already-changed file moves its size or mtime
            stat = path.stat()
            digest.update(f"{entry[3:]}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())


def _stat(digest: "hashlib._Hash", path: Path) -> None:
    if path.is_file():
        stat = path.stat()
        digest.update(f"{path.name}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())


def fingerprint(ctx: Context, host: str, cwd: str | None = None) -> str:
    """Changes when this session did work: its owned runs and their lanes; unattended, also the
    queue state and the main checkout."""
    digest = hashlib.sha256()
    mine = owned(ctx, host, cwd)
    for record in mine:
        _stat(digest, runs.runs_dir(ctx) / f"{record['ticket']}.json")
    trees = _worktrees(ctx, {str(r["branch"]) for r in mine if r.get("branch")})
    if project.unattended(ctx, host):
        trees.append(ctx.project)
        for path in sorted((ctx.state / "queue").glob("*.json")):
            _stat(digest, path)
    for where in sorted(set(trees)):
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
    mark = fingerprint(ctx, str(event.get("session_id") or ""), event.get("cwd"))
    previous = store["sessions"].get(session)
    if event.get("stop_hook_active") and previous is not None and previous.get("fingerprint") == mark:
        return None  # no progress since the last block: blocking again would not resolve it
    store["sessions"][session] = {"fingerprint": mark}
    write_json(path, store)
    host = str(event.get("session_id") or "")
    return why.replace("<session>", host) if host else why
