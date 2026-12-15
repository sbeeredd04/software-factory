"""The re-waker: relaunch an unattended session that died while work remains.

The unattended session's hooks beat: SessionStart (status --hook), Stop and every guarded Bash
command write .factory/autopilot/heartbeat.json. `factory autopilot wake --command CMD` is one
tick. It launches CMD only when the heartbeat and the last wake are both older than
--stale-minutes, `next` names a ticket, and fewer than --max-per-day wakes happened today (a
crash loop stops there). CMD runs detached through /bin/sh in the project, with
FACTORY_UNATTENDED=1, its output appended to .factory/autopilot/waker.log. CMD comes only from
the command line of the schedule the director installs, never from a project file the agent can
edit, because the waker runs it outside the guard. For the same reason the tick refuses
(wake_refused) in an unattended process, and the guard denies it in a marked session.

`factory autopilot waker --print launchd|loop` prints that schedule: a launchd property list
(StartInterval, see man launchd.plist) or a POSIX shell loop. It loads nothing. The default CMD is
`claude -p PROMPT --permission-mode auto --permission-prompts none`, the documented unattended form
(code.claude.com/docs/en/headless): without a mode, -p starts in Manual mode and denies every call that
needs approval; without --bare it loads the project's hooks as an interactive session would.
A session that is alive but silent past --stale-minutes looks dead; a second session then works
beside it, and claims keep the two off the same run.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import plistlib
import shlex
import subprocess

from factory_cli.common import Context, FactoryError, file_lock, now, parse_time, read_json, write_json

BEAT = ("autopilot", "heartbeat.json")
WOKEN = ("autopilot", "waker.json")
LOG = ("autopilot", "waker.log")
PROMPT = "Continue the factory autopilot: run factory next, claim the ticket it names and work it to done."
COMMAND = f"claude -p {shlex.quote(PROMPT)} --permission-mode auto --permission-prompts none"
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


def wake(ctx: Context, command: str, stale: int, cap: int) -> dict:
    """One tick: launch command when the session is stale, work remains and the day's cap allows."""
    from factory_cli import next as next_mod  # next imports modules that import this one

    lock = ctx.state.joinpath(*WOKEN).with_name(".waker.lock")
    lock.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(lock):
        woken = _read(ctx, WOKEN).get("woken") or []
        ages = [age for age in (_minutes_since(_read(ctx, BEAT).get("at")), _minutes_since(woken[-1] if woken else None))
                if age is not None]
        if ages and min(ages) < stale:
            return {"action": "none", "reason": "alive", "minutes_since": round(min(ages), 1)}
        picked = next_mod.pick(ctx)
        if picked.get("ticket") is None:
            return {"action": "none", "reason": f"no work: {picked.get('reason')}"}
        today = now()[:10]
        if sum(1 for stamp in woken if str(stamp).startswith(today)) >= cap:
            return {"action": "none", "reason": f"wake cap reached: {cap} wakes today; the session keeps dying, "
                    "so the waker stops until the next UTC day"}
        pid = _launch(ctx, command)
        write_json(ctx.state.joinpath(*WOKEN), {"schema": 1, "woken": [*woken, now()][-50:]})
    return {"action": "launched", "ticket": picked["ticket"], "pid": pid, "command": command}


def _launch(ctx: Context, command: str) -> int:
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_CODE_SESSION_ID"}
    env["FACTORY_UNATTENDED"] = "1"
    with open(ctx.state.joinpath(*LOG), "ab") as log:
        proc = subprocess.Popen(["/bin/sh", "-c", command], cwd=ctx.project, env=env, stdin=subprocess.DEVNULL,
                                stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return proc.pid


def schedule(ctx: Context, fmt: str, interval: int, command: str, stale: int, cap: int) -> dict:
    """The launchd job or shell loop that runs one tick every interval seconds; printed, never loaded."""
    tick = [str(ctx.plugin_root / "bin" / "factory"), "--project", str(ctx.project), "autopilot", "wake",
            "--command", command, "--stale-minutes", str(stale), "--max-per-day", str(cap)]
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


def _tick(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import project  # project imports this module for the SessionStart beat

    if project.unattended(ctx):
        raise FactoryError("wake_refused", "an unattended session cannot run the re-waker's tick: it launches a "
                           "command outside the guard; the schedule runs it from the director's environment")
    return wake(ctx, args.command, args.stale_minutes, args.max_per_day)


def register(inner: argparse._SubParsersAction) -> None:
    """Add `autopilot wake` and `autopilot waker --print launchd|loop` under autopilot."""
    tick = inner.add_parser("wake", help="one re-waker tick: relaunch the unattended session when its heartbeat "
                            "is stale and next has work")
    printer = inner.add_parser("waker", help="print the launchd job or shell loop that runs the tick; loads nothing")
    printer.add_argument("--print", dest="fmt", choices=("launchd", "loop"), required=True)
    printer.add_argument("--interval", type=int, default=600, help="seconds between ticks; default 600")
    for parser in (tick, printer):
        parser.add_argument("--command", default=COMMAND, help="what to launch; default claude -p with the "
                            "autopilot prompt")
        parser.add_argument("--stale-minutes", type=int, default=STALE_MINUTES)
        parser.add_argument("--max-per-day", type=int, default=MAX_PER_DAY)
    tick.set_defaults(func=_tick)
    printer.set_defaults(func=lambda a, ctx: schedule(ctx, a.fmt, a.interval, a.command, a.stale_minutes,
                                                      a.max_per_day))
