"""Verified work that is not merged yet: which branch holds it, and where the next run starts.

A second ask usually builds on the first. Until somebody merges it, verified work is on its run's branch and nowhere
else, so a run begun there starts from it, and begin and seal name the tickets whose work a branch holds.
"""

from __future__ import annotations

import subprocess

from factory_cli import config, runs
from factory_cli.common import Context

VERIFIED = ("integrate", "report", "done")  # the phases only a passed verify leads to


def _git(ctx: Context, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False)


def _tip(ctx: Context, branch: str) -> str | None:
    return _git(ctx, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}^{{commit}}").stdout.strip() or None


def shared(ctx: Context) -> tuple[str, str] | None:
    """(name, tip) of the branch finished work goes into: the integration branch, else the default one, when it is here."""
    cfg = config.load(ctx)["run"]
    for name in filter(None, (cfg.get("integration_branch"), cfg.get("default_branch"))):
        tip = _tip(ctx, name)
        if tip:
            return name, tip
    return None


def holds(ctx: Context, commit: str, older: str) -> bool:
    return _git(ctx, "merge-base", "--is-ancestor", older, commit).returncode == 0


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
        tip = _tip(ctx, str(record.get("branch"))) if record.get("phase") in VERIFIED else None
        if tip is None or record["ticket"] == ticket or (into and (tip == into[1] or holds(ctx, into[1], tip))):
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
