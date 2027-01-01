"""One shell command with a timeout, and one evidence item: what verify and its callers share.

A command runs in its own process group under /bin/sh. However it ends, the whole group is
killed before the caller goes on, so nothing it started keeps running: not while the fair base
restores the tree, and not as a server of the old code that answers the next run. A command
that runs out of time gets an interrupt first, so a test runner can undo what its tests set up.
Output details are clipped and home paths are masked.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

_HOME = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")


def clip(text: str, *, failure: bool = False) -> str:
    """At most 240 characters: the start, then the end, where runners name what failed."""
    masked = _HOME.sub("/…", text or "")
    text = " ".join(masked.split())
    if len(text) <= 240:
        return text
    head, tail = text[:80], text[-155:]
    if failure:
        # A long traceback can hide the exception. Keep the final assertion intact.
        error = re.search(r"^[ \t]*[\w.]*(?:Error|Exception)(?: \[[\w.]+\])?:[^\n]+", masked, re.MULTILINE)
        if error:
            cause = " ".join(error.group().split())[:70]
            if cause not in head and cause not in tail:
                head = f"{head[:75 - len(cause)]} ... {cause}"
    return f"{head} ... {tail}"


GRACE = 5  # seconds an interrupted command gets to clean up


def _reap(proc: subprocess.Popen[str], seconds: int) -> None:
    if proc.poll() is None or not proc.stdout.closed:
        with suppress(subprocess.TimeoutExpired, ValueError):
            proc.communicate(timeout=seconds)


def kill(proc: subprocess.Popen[str], grace: int = 0) -> None:
    """Stop the command and all that it started, after grace seconds with an interrupt when grace is given."""
    if grace:
        with suppress(OSError):
            os.killpg(proc.pid, signal.SIGINT)
        _reap(proc, grace)
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except OSError:
        if proc.poll() is None:
            proc.kill()
    _reap(proc, 5)


RETRY = 300  # seconds; a longer limit is not spent twice, since the claim on a run lasts an hour


def run_shell(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """Run one command. A timeout is an error, not a failure of the change, and a verdict on it stops the run for a person:
    the command gets a second try first, since a busy machine is the usual reason."""
    outcome = run_once(command, cwd, timeout, env)
    if outcome["result"] != "error" or timeout > RETRY:
        return outcome
    outcome = run_once(command, cwd, timeout, env)
    return {**outcome, "detail": f"{outcome['detail']}, twice"} if outcome["result"] == "error" else outcome


def strict(command: str) -> str:
    """A recorded check as the kernel runs it: a pipe is as red as its reddest program, where /bin/sh knows pipefail. Not for
    an example's run line: there `... | grep -q` is common, and it may end the writer early."""
    return f"(set -o pipefail) 2>/dev/null && set -o pipefail\n{command}"


def run_check(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """Run one recorded test or lint command (strict)."""
    return run_shell(strict(command), cwd, timeout, env)


def run_once(command: str, cwd: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    argv = ["/bin/sh", "-c", command]
    if signal.getsignal(signal.SIGINT) == signal.SIG_IGN:
        # A background launcher can ignore interrupts. Reset only the child, before the shell inherits that policy.
        reset = "import os, signal, sys; signal.signal(signal.SIGINT, signal.SIG_DFL); os.execv(sys.argv[1], sys.argv[1:])"
        argv = [sys.executable, "-I", "-S", "-c", reset, *argv]
    proc = subprocess.Popen(
        argv,
        cwd=cwd,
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
        kill(proc, GRACE)
        return {"result": "error", "code": None, "detail": f"timeout after {timeout}s"}
    except BaseException:
        kill(proc)  # interrupted: the command's process group goes before the tree is restored
        raise
    with suppress(OSError):
        os.killpg(proc.pid, signal.SIGKILL)  # what it left running: a server it started and never reached to stop
    code = proc.returncode
    output = "\n".join(part for part in (out, err) if part)
    if code == 0:
        return {"result": "pass", "code": 0, "detail": clip(err or out), "output": output}
    return {"result": "fail", "code": code, "detail": clip(err or out, failure=True) or f"exit {code}", "output": output}


def item(check: str, command: str, result: str, detail: str) -> dict:
    return {"check": check, "command": command, "result": result, "detail": detail}
