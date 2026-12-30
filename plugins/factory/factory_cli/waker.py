"""The re-waker: relaunch an unattended session that died while work remains.

The unattended session's hooks beat: SessionStart (status --hook), Stop and every guarded Bash
command write .factory/autopilot/heartbeat.json. `factory autopilot wake --command CMD` is one
tick. It launches CMD only when the heartbeat and the last wake are both older than
--stale-minutes, `next` names a ticket, fuel is left (fuel.py), and fewer than --max-per-day wakes
happened today (a crash loop stops there). CMD runs detached through /bin/sh in the project, with
FACTORY_UNATTENDED=1; its stdout goes to .factory/autopilot/results/, its stderr to waker.log.
Each tick first reads finished results: a total_cost_usd with a session_id (the documented
--output-format json result) replaces that session's transcript estimate in the fuel ledger. CMD comes only from
the command line of the schedule the director installs, never from a project file the agent can
edit, because the waker runs it outside the guard. For the same reason the tick refuses
(wake_refused) in an unattended process and, inside Claude Code (CLAUDECODE or a claude ancestor),
without a terminal on stdin, and the guard denies it in a marked session. The terminal check is
defence in depth, not a hard gate; the launchd job and the loop have no terminal and no claude ancestor.

`factory autopilot waker --print launchd|loop` prints that schedule: a launchd property list
(StartInterval, see man launchd.plist) or a POSIX shell loop. It loads nothing. The default CMD is
`claude -p PROMPT --permission-mode auto --permission-prompts none`, the documented unattended form
(code.claude.com/docs/en/headless): without a mode, -p starts in Manual mode and denies every call that
needs approval; without --bare it loads the project's hooks as an interactive session would. It adds
--output-format json, --max-turns (agentic turns, not the Stop-hook turns the fuel ledger counts, so
a flag of its own) and --max-budget-usd set to the USD left before the run's or the day's cap
(code.claude.com/docs/en/cli-reference; the budget is a client estimate and can overshoot, so the
ledger's caps stay the hard stop for next and claim).
Inside Claude Code (CLAUDECODE or a claude ancestor) or in an unattended process, a --stale-minutes below
the default counts as the default, so a session cannot force a relaunch beside itself.
CMD runs in its own process group (start_new_session). Once the launch's leader is gone, the next tick
signals that group (SIGTERM, then SIGKILL; "reaped" in the result), so tool children the agent left
behind stop writing before a new session starts. The default CMD gets a minted --session-id; once that
launch is gone the tick ends its session's live claims, so the relaunch takes the runs over at once.
Before it picks, the tick syncs the ticket queue and the pull requests (a failure is reported, not fatal).
A session that is alive but silent past --stale-minutes looks dead; a second session then works
beside it, and claims keep the two off the same run.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import plistlib
import shlex
import signal
import subprocess
import sys
import time
import uuid

from factory_cli import autopilot, focus, fuel
from factory_cli.common import Context, FactoryError, file_lock, now, parse_time, read_json, write_json

BEAT = ("autopilot", "heartbeat.json")
WOKEN = ("autopilot", "waker.json")
LOG = ("autopilot", "waker.log")
PROMPT = ("Continue the factory autopilot: run factory next, claim the ticket it names and work it until it is "
          "done or merge-ready.")
RESULTS = ("autopilot", "results")
MAX_TURNS = 200
STALE_MINUTES = 20
MAX_PER_DAY = 24


def beat(ctx: Context, host: str | None, source: str) -> None:
    path = ctx.state.joinpath(*BEAT)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json(path, {"schema": 1, "at": now(), "session": host, "source": source})


def _read(ctx: Context, parts: tuple[str, ...]) -> dict:
    path = ctx.state.joinpath(*parts)
    try:
        data = read_json(path) if path.is_file() else {}
    except (FactoryError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def _minutes_since(stamp: str | None) -> float | None:
    try:
        return (parse_time(now()) - parse_time(stamp)).total_seconds() / 60 if stamp else None
    except (ValueError, TypeError):
        return None


def default_command(budget: float | None, max_turns: int, session: str | None = None, target: str | None = None) -> str:
    """claude -p in its documented unattended form, json result, turn limit and the fuel left as budget. With
    session, --session-id (a UUID, code.claude.com/docs/en/cli-reference) fixes the id the hooks receive and
    the claims record as host_session, so the waker can tell this launch's claims apart once it dies."""
    prompt = PROMPT if not target else (f"Continue only goal {target} and its unfinished prerequisites. "
                                       f"Run factory next --ticket {target}. If no ticket is ready, report why and stop.")
    command = (f"claude -p {shlex.quote(prompt)} --permission-mode auto --permission-prompts none "
               f"--output-format json --max-turns {max_turns}")
    command += f" --session-id {shlex.quote(session)}" if session else ""
    return command + (f" --max-budget-usd {budget:.2f}" if budget is not None else "")


def _alive(pid: object) -> bool:
    if not pid:
        return False
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, ValueError, TypeError):
        return False
    except PermissionError:
        return True
    return True


def _reap(pid: object) -> bool:
    """The launch's leader is gone; stop what its process group left behind. CMD runs in its own
    session (start_new_session), so the group id is the leader's pid and holds the agent's tool
    children, which would otherwise keep writing after the agent died. SIGTERM, then SIGKILL.
    True when a group was still there. Called only after the leader is gone: a pid is not reused
    while a process group with that id exists, so the group signalled is the launch's own."""
    try:
        group = int(pid)  # type: ignore[arg-type]
        os.killpg(group, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, ValueError, TypeError):
        return False
    for _ in range(20):
        time.sleep(0.1)
        try:
            os.killpg(group, 0)
        except (ProcessLookupError, PermissionError):
            return True
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGKILL)
    return True


def _result(path) -> dict | None:
    try:
        text = path.read_text(encoding="utf-8").strip()
        data = json.loads(text.splitlines()[-1] if text else "null")
    except (OSError, ValueError, IndexError):
        return None
    return data if isinstance(data, dict) else None


def _settle(ctx: Context, state: dict) -> list[dict]:
    """Charge each finished headless run's total_cost_usd in place of its session's estimate."""
    keep, settled = [], []
    for item in state.get("results") or []:
        path = ctx.state.joinpath(*RESULTS, str(item.get("file")))
        data = _result(path) if path.is_file() else None
        cost, session = (data or {}).get("total_cost_usd"), (data or {}).get("session_id")
        if isinstance(cost, (int, float)) and isinstance(session, str) and session:
            fuel.settle(ctx, session, float(cost), item.get("ticket"))
            settled.append({"session": session, "usd": cost})
        elif _alive(item.get("pid")):
            keep.append(item)
            continue
        with contextlib.suppress(OSError):
            path.unlink()
    state["results"] = keep
    return settled


def _end_claims(ctx: Context, dead: str | None) -> list[str]:
    """End the live claims of the dead launch's session; the relaunch takes those runs over (claims.expire_host)."""
    from factory_cli import claims, runs  # runs imports modules that import this one

    if not dead:
        return []
    try:
        return claims.expire_host(runs.runs_dir(ctx), dead)
    except (FactoryError, OSError) as error:
        sys.stderr.write(f"factory waker: ending the dead launch's claims failed: {error}\n")
        return []


def _sync(ctx: Context) -> dict:
    """Pull the ticket queue and read the open pull requests before picking, so new tickets, merged or green
    pull requests and review threads count. A step that raises is reported, never fatal, and next reads the last
    sync; every gh call has a timeout (remote.GH_TIMEOUT), reported here as gh_timeout, so a hung gh cannot hold
    the waker lock; a pull request gh failed to answer for keeps the last sync's entry (kept)."""
    from factory_cli import pr_tend, queue  # both import modules that import this one

    synced = {}
    for name, step in (("queue", queue.sync), ("prs", pr_tend.sync)):
        try:
            done = step(ctx)
            kept = done.get("kept") if isinstance(done, dict) else None
            synced[name] = f"kept last for {', '.join(kept)}" if kept else "ok"
        except (FactoryError, OSError, subprocess.SubprocessError) as error:
            synced[name] = f"failed: {getattr(error, 'code', type(error).__name__)}"
    return synced


def _check_launcher(ctx: Context) -> None:
    from factory_cli import setup

    if setup.active_profile(ctx) == "portable":
        raise FactoryError("wake_refused", "Portable setup has no verified launcher or host hooks.")


def wake(ctx: Context, command: str | None, stale: int, cap: int, max_turns: int = MAX_TURNS) -> dict:
    """One tick: settle finished runs' costs; launch when the session is stale, work and fuel remain and the
    day's wake cap allows."""
    from factory_cli import next as next_mod  # next imports modules that import this one

    _check_launcher(ctx)
    lock = ctx.state.joinpath(*WOKEN).with_name(".waker.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(lock):
        state = _read(ctx, WOKEN)
        settled = _settle(ctx, state)
        write_json(ctx.state.joinpath(*WOKEN), {"schema": 1, **state})
        woken = state.get("woken") or []
        heartbeat = _read(ctx, BEAT)
        ages = [age for age in (_minutes_since(heartbeat.get("at")), _minutes_since(woken[-1] if woken else None))
                if age is not None]
        if _alive(state.get("last_pid")):  # a long silent command is not a dead session
            return {"action": "none", "reason": "previous launch alive", "pid": state["last_pid"], "settled": settled}
        reaped = _reap(state.get("last_pid")) if state.get("last_pid") else False
        dead = state.pop("last_session", None)
        ended = _end_claims(ctx, dead)
        if dead:
            # Keep the session key even when this tick has to wait. A later tick must
            # still see its goal if the launch died before sending its first heartbeat.
            state["previous_session"] = dead
        if state.pop("last_pid", None) is not None or dead:  # reap a dead launch's group once, never a reused pid's later
            write_json(ctx.state.joinpath(*WOKEN), {"schema": 1, **state})
        if ages and min(ages) < stale:
            return {"action": "none", "reason": "alive", "minutes_since": round(min(ages), 1), "settled": settled, "reaped": reaped}
        synced = _sync(ctx)
        prior = state.get("previous_session")
        # A new unattended session may have taken over since the last launch.
        recent = heartbeat.get("session")
        if isinstance(recent, str) and recent.strip() and (
            not prior or not woken or str(heartbeat.get("at", "")) > str(woken[-1])
        ):
            prior = recent
        target = focus.read(ctx, prior)
        picked = next_mod.pick(ctx, ticket=target, for_wake=True)
        if picked.get("ticket") is None:
            return {"action": "none", "reason": f"no work: {picked.get('reason')}", "settled": settled, "reaped": reaped,
                    "synced": synced}
        budget = fuel.remaining_usd(ctx, picked["ticket"])
        if (budget is not None and budget <= 0) or fuel.run_over(ctx, picked["ticket"]) or fuel.day_over(ctx):
            return {"action": "none", "reason": f"fuel spent for {picked['ticket']} or today (factory fuel show)",
                    "settled": settled, "reaped": reaped}
        today = now()[:10]
        if sum(1 for stamp in woken if str(stamp).startswith(today)) >= cap:
            return {"action": "none", "reason": f"wake cap reached: {cap} wakes today; the session keeps dying, "
                    "so the waker stops until the next UTC day", "settled": settled, "reaped": reaped}
        session = None if command else str(uuid.uuid4())  # a custom command's session id is its own
        if target:
            if session is None:
                return {"action": "none", "reason": f"custom command cannot inherit focus on {target}",
                        "settled": settled, "reaped": reaped, "synced": synced}
            focus.save(ctx, session, target)
        command = command or default_command(budget, max_turns, session, target)
        name = f"{now().replace(':', '')}-{len(woken)}.json"
        pid = _launch(ctx, command, name)
        results = [*(state.get("results") or []), {"file": name, "pid": pid, "ticket": picked["ticket"]}][-50:]
        write_json(ctx.state.joinpath(*WOKEN), {"schema": 1, "woken": [*woken, now()][-50:], "results": results,
                                                 "last_pid": pid, **({"last_session": session} if session else {})})
    return {"action": "launched", "ticket": picked["ticket"], "pid": pid, "session": session, "command": command,
            "settled": settled, "reaped": reaped, "claims_ended": ended}


def _launch(ctx: Context, command: str, name: str) -> int:
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_SESSION_ID"}
    env["FACTORY_UNATTENDED"] = "1"
    out = ctx.state.joinpath(*RESULTS, name)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(ctx.state.joinpath(*LOG), "ab") as log, open(out, "wb") as result:
        proc = subprocess.Popen(["/bin/sh", "-c", command], cwd=ctx.project, env=env, stdin=subprocess.DEVNULL,
                                stdout=result, stderr=log, start_new_session=True)
    return proc.pid


def schedule(ctx: Context, fmt: str, interval: int, command: str | None, stale: int, cap: int,
             max_turns: int = MAX_TURNS) -> dict:
    """The launchd job or shell loop that runs one tick every interval seconds; printed, never loaded."""
    _check_launcher(ctx)
    tick = [str(ctx.plugin_root / "bin" / "factory"), "--project", str(ctx.project), "autopilot", "wake",
            *(["--command", command] if command else []), "--stale-minutes", str(stale), "--max-per-day", str(cap),
            "--max-turns", str(max_turns)]
    label = "dev.factory.waker." + hashlib.sha256(str(ctx.project).encode()).hexdigest()[:12]
    log = str(ctx.state.joinpath(*LOG))
    if fmt == "launchd":
        text = plistlib.dumps({
            "Label": label, "ProgramArguments": tick, "StartInterval": interval, "RunAtLoad": False,
            "WorkingDirectory": str(ctx.project), "StandardOutPath": log, "StandardErrorPath": log,
            "EnvironmentVariables": {"PATH": os.environ.get("PATH", "/usr/bin:/bin")},
        }).decode()
    else:
        text = (f"#!/bin/sh\n# factory re-waker for {shlex.quote(str(ctx.project))}: one tick every {interval}s\n"
                f"while :; do\n  {shlex.join(tick)} >> {shlex.quote(log)} 2>&1\n  sleep {interval}\ndone\n")
    return {"format": fmt, "label": label, "interval": interval, "text": text, "loaded": False}


def _under_claude() -> bool:
    return autopilot.under_claude()


def _tick(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import project  # project imports this module for the SessionStart beat

    if project.unattended(ctx):
        raise FactoryError("wake_refused", "an unattended session cannot run the re-waker's tick: it launches a "
                           "command outside the guard; the schedule runs it from the director's environment")
    inside = bool(os.environ.get("CLAUDECODE")) or os.environ.get("FACTORY_UNATTENDED") == "1" or _under_claude()
    if not autopilot.terminal() and inside:
        raise FactoryError("wake_refused", "inside Claude Code the re-waker's tick needs a terminal on stdin: it is "
                           "the director's, run by the schedule they installed (launchd or the loop) or from their shell")
    stale = max(args.stale_minutes, STALE_MINUTES) if inside else args.stale_minutes  # no forced relaunch from inside
    return wake(ctx, args.command, stale, args.max_per_day, args.max_turns)


def register(inner: argparse._SubParsersAction) -> None:
    """Add `autopilot wake` and `autopilot waker --print launchd|loop` under autopilot."""
    tick = inner.add_parser("wake", help="one re-waker tick: relaunch the unattended session when its heartbeat "
                            "is stale and next has work")
    printer = inner.add_parser("waker", help="print the launchd job or shell loop that runs the tick; loads nothing")
    printer.add_argument("--print", dest="fmt", choices=("launchd", "loop"), required=True)
    printer.add_argument("--interval", type=int, default=600, help="seconds between ticks; default 600")
    for parser in (tick, printer):
        parser.add_argument("--command", help="what to launch; default claude -p with the autopilot prompt, "
                            "--output-format json, --max-turns and --max-budget-usd from the fuel left")
        parser.add_argument("--max-turns", type=int, default=MAX_TURNS, help="--max-turns for the default command")
        parser.add_argument("--stale-minutes", type=int, default=STALE_MINUTES)
        parser.add_argument("--max-per-day", type=int, default=MAX_PER_DAY)
    tick.set_defaults(func=_tick)
    printer.set_defaults(func=lambda a, ctx: schedule(ctx, a.fmt, a.interval, a.command, a.stale_minutes,
                                                      a.max_per_day, a.max_turns))
