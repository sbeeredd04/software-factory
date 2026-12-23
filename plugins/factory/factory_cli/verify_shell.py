"""One shell command with a timeout, and one evidence item: what verify and its callers share.

A command runs in its own process group under /bin/sh. A timeout, or an interrupt that
unwinds through it, kills the whole group before the caller goes on, so nothing it started
keeps running while the fair base restores the tree. Output details are clipped and home
paths are masked.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
from pathlib import Path

_HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")


def clip(text: str) -> str:
    """At most 240 characters: the start, then the end, where runners name what failed."""
    text = " ".join(_HOME.sub("/…", text or "").split())
    return text if len(text) <= 240 else f"{text[:80]} ... {text[-155:]}"


def kill(proc: subprocess.Popen[str]) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        proc.kill()
    try:
        proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        pass


RETRY = 300  # seconds; a longer limit is not spent twice, since the claim on a run lasts an hour


def run_shell(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """Run one command. A timeout is an error, not a failure of the change, and a verdict on it stops the run for a person:
    the command gets a second try first, since a busy machine is the usual reason."""
    outcome = run_once(command, cwd, timeout, env)
    if outcome["result"] != "error" or timeout > RETRY:
        return outcome
    outcome = run_once(command, cwd, timeout, env)
    return {**outcome, "detail": f"{outcome['detail']}, twice"} if outcome["result"] == "error" else outcome


def run_once(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    proc = subprocess.Popen(
        command,
        cwd=cwd,
        shell=True,
        executable="/bin/sh",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
        start_new_session=True,
        env=env,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill(proc)
        return {"result": "error", "code": None, "detail": f"timeout after {timeout}s"}
    except BaseException:
        kill(proc)  # interrupted: the command's process group goes before the tree is restored
        raise
    code = proc.returncode
    output = "\n".join(part for part in (out, err) if part)
    if code == 0:
        return {"result": "pass", "code": 0, "detail": clip(err or out), "output": output}
    return {"result": "fail", "code": code, "detail": clip(err or out) or f"exit {code}", "output": output}


def item(check: str, command: str, result: str, detail: str) -> dict:
    return {"check": check, "command": command, "result": result, "detail": detail}
