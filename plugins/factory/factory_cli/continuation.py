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

import contextlib
import hashlib
import re
import shlex
import subprocess
import unicodedata
from dataclasses import replace
from pathlib import Path

from factory_cli import claims, config, focus, next as next_mod, next_step, project, queue, runs, trailers, untracked
from factory_cli.common import Context, FactoryError, changes, read_json, worktrees, write_json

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
    return next((place for place, _branch in worktrees(ctx.project)), ctx.project.resolve())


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


def where(ctx: Context, record: dict, cwd: str | None) -> Context:
    """ctx in the run's lane when the session works there: a hook stands where the session was started."""
    lanes, main = _worktrees(ctx, {str(record.get("branch"))}), _main_checkout(ctx)
    inside = next((lane for lane in lanes if cwd and _inside(Path(cwd).resolve(), [lane], main)), None)
    return replace(ctx, project=inside, home=ctx.home or ctx.project) if inside else ctx


def _host_owns(ctx: Context, record: dict, host: str) -> bool:
    return claims.label(claims.read_lock(runs.runs_dir(ctx), record["ticket"]), host) is not None


def _queue_work(ctx: Context) -> str | None:
    folder = (ctx.home or ctx.project) / str((config.load(ctx).get("queue") or {}).get("dir", "backlog"))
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
    host = str(event.get("session_id") or "")
    held = owned(ctx, host, event.get("cwd"))
    alone = project.unattended(ctx, host)
    target = focus.read(ctx, host)
    if target and held:
        allowed = next_mod.focused_tickets(ctx, target)
        other = [r for r in held if r["ticket"] not in allowed and r["phase"] in ACTIVE and not next_step.waits(ctx, r)]
        held = [r for r in held if allowed.get(r["ticket"]) == []]
        if other and not any(r["phase"] in ACTIVE for r in held):
            return (f"Run {other[0]['ticket']} still has work outside goal {target}. Preserve it for handoff. "
                    "Report the open claim and any required review. Do not begin more work on that ticket.")
    if target and alone and not held:
        # A parked or completed assignment must not restart on an unrelated queue item
        # or a question in the report. Existing claims still take the safety path below.
        return _focused_next(ctx, host, target)
    if alone and cfg.get("block_questions", True) is True and ends_on_question(event.get("last_assistant_message")):
        low = [r for r in held if r.get("tier", "low") != "high"]
        if held and not low:
            return None  # every owned run is high tier: the director is asked
        ticket, name = (low[0]["ticket"], next_step.name(ctx, low[0], host, host)) if low else ("<id>", "<session>")
        park = (" Park only for a class-I action (factory authority show), a high-tier run or a principle "
                "conflict, with a question rendered by factory ask.") if not low or next_step.parks(low[0]) else ""
        return (f"Unattended, so do not end the turn on a question. Pick the answer you would recommend, record "
                f"it with `factory assume {ticket} --session {name} <<'TEXT'` (the words on the next line), list it "
                "in the report, and continue; new scope, an intent mismatch or a spec contradiction takes the narrowest "
                f"reading.{park}")
    active = [r for r in held if r["phase"] in ACTIVE and not next_step.waits(ctx, r)]
    claimed = [r for r in active if _host_owns(ctx, r, host)]
    if claimed and not alone and waits(event.get("last_assistant_message")) and all(
            _untouched(ctx, record) for record in claimed):
        return None  # asked before the first edit: the answer is the director's
    if claimed or (active and alone):
        run = (claimed or active)[0]
        at = where(ctx, run, event.get("cwd"))
        park = (f" Or park it: `factory ask --ticket {run['ticket']} --session {next_step.name(at, run, host, host)} --action ... "
                "--cost ... --risk ... --default ... --yes-no ...` records the park.") if next_step.parks(run) else ""
        return (f"Run {run['ticket']} is claimed and in {run['phase']}; next: {next_step.step(at, run, host, host)}.{park}"
                + runs.job_note(run))
    if active:  # held only by working in the lane, and not marked: a person's session, at most once a turn
        if event.get("stop_hook_active"):
            return None
        run = active[0]
        return (f"An autopilot run owns this lane: run {run['ticket']} is in {run['phase']}. If this session is "
                f"that run's agent, pick it up with factory run show {run['ticket']}; if not, stop here and "
                "leave the lane to it.")
    if not alone:
        return None
    if target:
        return _focused_next(ctx, host, target)
    picked = next_mod.pick(ctx)
    if picked["ticket"]:
        return f"Unattended and ticket {picked['ticket']} is workable: run factory next --session <session> and work it."
    fresh = _queue_work(ctx)
    if fresh:
        return f"Unattended and the queue has a new workable ticket ({fresh}): run factory queue sync, then factory next."
    return None


def _focused_next(ctx: Context, host: str, target: str) -> str | None:
    # A session can claim a prerequisite under a separate worker label. Keep the
    # label on the command we suggest, exactly as the claim check requires.
    for label in dict.fromkeys([host, *claims.labels(runs.runs_dir(ctx), host).values()]):
        picked = next_mod.pick(ctx, label, target)
        if picked["ticket"]:
            return (f"Unattended goal {target}: ticket {picked['ticket']} is workable. "
                    f"Run factory next --ticket {target} --session {shlex.quote(label)}.")
    return None


def _worktrees(ctx: Context, branches: set[str]) -> list[Path]:
    """The project in each worktree that has one of branches checked out."""
    return [place for place, branch in worktrees(ctx.project) if branch in branches]


def _tree_state(digest: "hashlib._Hash", where: Path) -> None:
    head = subprocess.run(["git", "-C", str(where), "rev-parse", "HEAD"], capture_output=True, check=False)
    entries = []
    with contextlib.suppress(FactoryError):  # the branch may lack the project's folder
        entries = [entry for entry in changes(where) if not entry[1].startswith(".factory/")]  # .factory/: not the work
    digest.update(f"{where}\n".encode() + head.stdout + repr(entries).encode())
    for _state, name in entries:
        path = where / name
        if path.is_file():  # an edit to an already-changed file moves its size or mtime
            stat = path.stat()
            digest.update(f"{name!r}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())


def _stat(digest: "hashlib._Hash", path: Path) -> None:
    if path.is_file():
        stat = path.stat()
        digest.update(f"{path.name}:{stat.st_size}:{stat.st_mtime_ns}\n".encode())


def fingerprint(ctx: Context, host: str, cwd: str | None = None) -> str:
    """Changes when this session did work: its owned runs and their lanes; unattended, also the
    queue state and the main checkout."""
    digest = hashlib.sha256()
    mine = owned(ctx, host, cwd)
    target = focus.read(ctx, host)
    if target:
        chain = next_mod.focused_tickets(ctx, target)
        digest.update(target.encode())
        mine = [record for record in mine if record["ticket"] in chain]
        for ticket, blockers in sorted(chain.items()):
            digest.update(repr((ticket, blockers)).encode())
            _stat(digest, runs.runs_dir(ctx) / f"{ticket}.json")
            _stat(digest, ctx.state / "tickets" / ticket / "ticket.md")
            _stat(digest, ctx.state / "tickets" / ticket / "examples.lock")
    else:
        for record in mine:
            _stat(digest, runs.runs_dir(ctx) / f"{record['ticket']}.json")
    trees = _worktrees(ctx, {str(r["branch"]) for r in mine if r.get("branch")})
    if project.unattended(ctx, host):
        trees.append(ctx.project)
        if not target:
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
