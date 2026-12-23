"""Verified work that is not merged yet: which branch holds it, and where the next run starts.

A second ask usually builds on the first. Until somebody merges it, verified work is on its run's branch and nowhere
else, so a run begun there starts from it, and begin and seal name the tickets whose work a branch holds. Work merged on
the server counts as merged: begin asks the remote for its shared branches first.
"""

from __future__ import annotations

import contextlib
import os
import subprocess

from factory_cli import config, runs, setup_commit
from factory_cli.common import Context

VERIFIED = ("integrate", "report", "done")  # the phases only a passed verify leads to
FETCH_SECONDS = 20


def _git(ctx: Context, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False)


def _tip(ctx: Context, ref: str) -> str | None:
    return _git(ctx, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() or None


def _names(ctx: Context) -> list[str]:
    cfg = config.load(ctx)["run"]
    return list(dict.fromkeys(filter(None, (cfg.get("integration_branch"), cfg.get("default_branch")))))


def refresh(ctx: Context) -> None:
    """What the remote's shared branches hold now, best effort: without a network the last fetch counts."""
    for name in _names(ctx):
        if _tip(ctx, f"refs/remotes/origin/{name}"):
            with contextlib.suppress(subprocess.TimeoutExpired):
                subprocess.run(["git", "-C", str(ctx.project), "fetch", "--quiet", "origin", name], capture_output=True,
                               timeout=FETCH_SECONDS, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})


def holds(ctx: Context, commit: str, older: str) -> bool:
    return _git(ctx, "merge-base", "--is-ancestor", older, commit).returncode == 0


def shared(ctx: Context) -> tuple[str, str] | None:
    """(name, tip) of the branch finished work goes into: the integration branch, else the default one, here or on the
    remote, whichever is further."""
    for name in _names(ctx):
        here, there = _tip(ctx, f"refs/heads/{name}"), _tip(ctx, f"refs/remotes/origin/{name}")
        if here or there:
            return name, there if there and (not here or holds(ctx, there, here)) else here
    return None


def target(ctx: Context) -> str:
    """The branch a pull request goes into: the integration branch, or the one the repository starts from when the remote has
    no such branch, as in most projects. The remote is asked; when it does not answer, the last fetch counts."""
    into, trunk = config.load(ctx)["run"].get("integration_branch"), setup_commit.trunk(ctx)
    if not into:
        return trunk
    asked = None
    with contextlib.suppress(subprocess.TimeoutExpired):
        asked = subprocess.run(["git", "-C", str(ctx.project), "ls-remote", "--exit-code", "origin", f"refs/heads/{into}"],
                               capture_output=True, timeout=FETCH_SECONDS, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).returncode
    if asked in (0, 2):  # git's own answer: 2 is no such branch
        return into if asked == 0 else trunk
    fetched = _tip(ctx, f"refs/remotes/origin/{into}") or not _tip(ctx, f"refs/remotes/origin/{trunk}")
    return into if fetched else trunk


def _begun(record: dict) -> str:
    return next((str(e.get("at", "")) for e in record.get("history") or [] if e.get("event") == "created"), "")


def on(ctx: Context, ticket: str, branch: str | None) -> dict | None:
    """The latest run of another ticket on this branch; None when it is no other run's."""
    found = [r for r in runs.list_runs(ctx) if branch and r.get("branch") == branch and r.get("ticket") != ticket]
    return max(found, key=_begun, default=None)


def held(ctx: Context, ticket: str, commit: str) -> list[dict]:
    """[{ticket, branch}] of the other tickets' verified work that commit holds and the shared branch does not, oldest
    first."""
    into = shared(ctx)
    found = []
    for record in sorted(runs.list_runs(ctx), key=_begun):
        tip = _tip(ctx, f"refs/heads/{record.get('branch')}") if record.get("phase") in VERIFIED else None
        if tip is None or record["ticket"] == ticket or (into and holds(ctx, into[1], tip)):
            continue
        if holds(ctx, commit, tip):
            found.append({"ticket": record["ticket"], "branch": record["branch"]})
    return found


def start(ctx: Context, before: dict, head: str, apart: bool) -> str:
    """The commit a run begun on another run's branch starts from: that branch once its work is verified, else what it
    was cut from; the shared branch's tip when that holds it already, or when pull requests are to stay apart."""
    stands = head if before["phase"] in VERIFIED else str(before["base_sha"])
    into = shared(ctx)
    return into[1] if into and (apart or holds(ctx, into[1], stands)) else stands


def newest(ctx: Context, branch: str | None, head: str) -> str:
    """HEAD, or the remote's tip when a shared branch is checked out that is only behind it, with no change of its own."""
    there = _tip(ctx, f"refs/remotes/origin/{branch}") if branch in _names(ctx) else None
    if not there or not holds(ctx, there, head) or _git(ctx, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return head
    return there
