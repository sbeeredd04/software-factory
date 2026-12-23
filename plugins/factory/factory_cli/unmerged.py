"""Verified work that is not merged yet: which branch holds it, and where the next run starts.

A second ask usually builds on the first. Until somebody merges it, verified work is on its run's branch and nowhere
else, so a run begun there starts from it, and begin and seal name the tickets whose work a branch holds. Work merged on
the server counts as merged: begin asks the remote for its shared branches first.
"""

from __future__ import annotations

import subprocess

from factory_cli import config, runs, setup_commit
from factory_cli.common import Context, FactoryError

VERIFIED = ("integrate", "report", "done")  # the phases only a passed verify leads to


def _git(ctx: Context, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False)


def _tip(ctx: Context, ref: str) -> str | None:
    return _git(ctx, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() or None


def _names(ctx: Context) -> list[str]:
    """The branches no run works on: the integration branch, then those the repository may start from."""
    return list(dict.fromkeys(filter(None, (config.load(ctx)["run"].get("integration_branch"), *setup_commit.trunks(ctx)))))


def refresh(ctx: Context) -> None:
    """What the remote's shared branches hold now, best effort: without an answer the last fetch counts. One the server no
    longer has is forgotten here too, as git fetch --prune does."""
    names = _names(ctx)
    answer = setup_commit.from_remote(ctx, "ls-remote", "origin", *(f"refs/heads/{name}" for name in names))
    if answer is None:
        return
    there = [name for name in names if f"\trefs/heads/{name}\n" in answer]
    for name in set(names).difference(there):
        _git(ctx, "update-ref", "-d", f"refs/remotes/origin/{name}")
    if there:
        setup_commit.from_remote(ctx, "fetch", "--quiet", "origin", *(f"+refs/heads/{name}:refs/remotes/origin/{name}" for name in there))


def holds(ctx: Context, commit: str, older: str) -> bool:
    return _git(ctx, "merge-base", "--is-ancestor", older, commit).returncode == 0


def _named(ctx: Context) -> str | None:
    """The integration branch the director's file names; None when it names none or cannot be read."""
    try:
        run = config.director_table(ctx).get("run")
    except FactoryError:
        return None
    return run.get("integration_branch") if isinstance(run, dict) else None


def shared(ctx: Context) -> tuple[str, str] | None:
    """(name, tip) of the branch finished work goes into, here or on the remote, whichever is further: the integration branch,
    else the one the repository starts from. Once the remote has one of them, a branch that is only here does not count, since
    no pull request can go into it, unless the director's file names it. refresh() first for the server's own answer."""
    here, there, _head = setup_commit.branches(ctx)
    names = _names(ctx)
    remote = any(name in there for name in names)
    for name in names:
        mine, theirs = here.get(name), there.get(name)
        if theirs or (mine and (not remote or name == _named(ctx))):
            return name, theirs if theirs and (not mine or holds(ctx, theirs, mine)) else mine
    return None


def into(ctx: Context) -> tuple[str, str | None]:
    """shared() for the commands that act on the answer: preflight, the guard and landing. While no such branch exists it is
    the integration branch by name, with no tip. Refused (corrupt_grants) while the director's file cannot be read: no branch
    is safe to assume then."""
    named = config.integration_branch(ctx)
    return shared(ctx) or (named, None)


def lands(ctx: Context) -> bool:
    """The kernel merges finished work itself: only into an integration branch. Where the branch the repository starts
    from stands in for one, a person merges; a run ends with the work on its branch, or as a pull request ready to merge.
    Never raises: while the director's file cannot be read the answer is yes, and the commands that merge refuse on their
    own (corrupt_grants)."""
    named, found = config.load(ctx)["run"].get("integration_branch"), shared(ctx)
    return not named or (bool(found) and found[0] == named)


def lane_start(ctx: Context) -> str:
    """What a new lane is cut from: the branch finished work goes into, by name when its tip is here, else that commit."""
    found = shared(ctx)
    if not found:
        return "HEAD"
    return found[0] if _tip(ctx, f"refs/heads/{found[0]}") == found[1] else found[1]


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
    was cut from; the shared branch's tip when that holds it already. When pull requests are to stay apart: the shared
    branch's tip when it holds what that run was cut from, else that commit, never a branch that lags behind it."""
    base = str(before["base_sha"])
    stands = base if apart or before["phase"] not in VERIFIED else head
    into = shared(ctx)
    return into[1] if into and holds(ctx, into[1], stands) else stands


def newest(ctx: Context, branch: str | None, head: str) -> str:
    """HEAD, or the remote's tip when a shared branch is checked out that is only behind it, with no change of its own. An
    intent entry that no commit has yet, such as a strike's rule, is no such change: begin takes it along."""
    there = _tip(ctx, f"refs/remotes/origin/{branch}") if branch in _names(ctx) else None
    changed = _git(ctx, "status", "--porcelain", "--untracked-files=no", "--", ":/", ":(exclude).factory/intent").stdout.strip()
    if not there or changed or not holds(ctx, there, head):
        return head
    return there
