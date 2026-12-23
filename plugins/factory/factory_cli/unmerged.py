"""Verified work that is not merged yet: which branch holds it, where the next run starts, and where a run's own change does.

A second ask usually builds on the first. Until somebody merges it, verified work is on its run's branch and nowhere
else, so a run begun there starts from it, and begin and seal name the tickets whose work a branch holds. Work merged on
the server counts as merged: begin asks the remote for its shared branches first. A branch also takes others' work in while
its run is open. That is not the run's change, so verify and the tier start after it (own_start).
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess

from factory_cli import config, runs, setup_commit, tickets
from factory_cli.common import Context, FactoryError

VERIFIED = ("integrate", "report", "done")  # the phases only a passed verify leads to
_SHA = re.compile(r"[0-9a-fA-F]{4,64}\Z")
# Who made a joined commit, and when: always the same, so asking again gives the same commit.
_JOINER = {f"GIT_{who}_{what}": said for who in ("AUTHOR", "COMMITTER")
           for what, said in (("NAME", "factory"), ("EMAIL", "factory"), ("DATE", "2000-01-01T00:00:00Z"))}


def _git(ctx: Context, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(ctx.project), *args], capture_output=True, text=True, check=False, env=env)


def _tip(ctx: Context, ref: str) -> str | None:
    return _git(ctx, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").stdout.strip() or None


def _names(ctx: Context) -> list[str]:
    """The branches no run works on: the integration branch, then those the repository may start from."""
    return list(dict.fromkeys(filter(None, (config.load(ctx)["run"].get("integration_branch"), *setup_commit.trunks(ctx)))))


def checked_out(ctx: Context) -> str:
    """The branch checked out here; empty on a detached HEAD."""
    return _git(ctx, "branch", "--show-current").stdout.strip()


def require_branch(ctx: Context, record: dict) -> None:
    """Refuse unless the run's branch is checked out: the checks run on this tree, and the report names that branch."""
    from factory_cli import continuation  # it imports modules that import this one

    here, mine = checked_out(ctx), str(record.get("branch"))
    if here != mine:
        lane = next(iter(continuation._worktrees(ctx, {mine})), None)  # git switches to no branch another worktree has
        raise FactoryError("wrong_branch", f"this checkout is on '{here or 'a detached HEAD'}', not on '{mine}', the branch of "
                           f"run '{record.get('ticket')}'; {f'cd {shlex.quote(str(lane))}' if lane else f'git switch {mine}'}, then "
                           "run the command again")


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


def _patch_ids(ctx: Context, *shown: str) -> set[str]:
    """The patch-id of every diff that the git command prints."""
    flags = ("--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", "--binary", "--full-index")
    text = subprocess.run(["git", "-C", str(ctx.project), *shown[:1], *flags, *shown[1:]], capture_output=True, check=False).stdout
    ids = subprocess.run(["git", "-C", str(ctx.project), "patch-id", "--stable"], input=text, capture_output=True, check=False)
    return {line.split()[0] for line in ids.stdout.decode("ascii", "replace").splitlines() if line.strip()}


def merged(ctx: Context, into: str, tip: str) -> bool:
    """True when into holds the work of tip: its commits, the same commits made again (a rebase merge), or their sum as
    one commit (a squash merge)."""
    if holds(ctx, into, tip):
        return True
    fork = _git(ctx, "merge-base", into, tip).stdout.strip()
    if not fork:
        return False
    again = _git(ctx, "cherry", into, tip).stdout.splitlines()
    if again and all(line.startswith("-") for line in again):
        return True
    paths = [path for path in _git(ctx, "diff", "--name-only", "--no-renames", "-z", fork, tip).stdout.split("\0") if path]
    whole = _patch_ids(ctx, "diff", fork, tip)
    return bool(whole) and whole <= _patch_ids(ctx, "log", "-p", "--no-merges", "--format=commit %H", f"{fork}..{into}", "--", *paths)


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


def lane_start(ctx: Context, ticket: str) -> str:
    """What a new lane is cut from: the work of the tickets that this one comes after, as begin has it; else the branch finished work goes into, by name when its tip is here, else that commit. Where
    that lacks the set-up, begin would refuse the lane, so it starts where the run in this checkout was cut, else at HEAD."""
    named, found = below(ctx, ticket, tickets.meta(ctx, ticket)["after"]), shared(ctx)
    if named:
        return named
    if not found or setup_commit.lost(ctx, found[1]):
        here = on(ctx, "", checked_out(ctx))
        return str(here["base_sha"]) if here else _tip(ctx, "HEAD") or "HEAD"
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
    listed = _git(ctx, "for-each-ref", f"--merged={commit}", "--format=%(refname:lstrip=2) %(objectname)", "refs/heads")
    tips = dict(line.rsplit(" ", 1) for line in listed.stdout.splitlines())
    found = [record for record in sorted(runs.list_runs(ctx), key=_begun)
             if record.get("phase") in VERIFIED and record["ticket"] != ticket and record.get("branch") in tips]
    into = shared(ctx) if found else None
    return [{"ticket": record["ticket"], "branch": record["branch"]} for record in found
            if not (into and merged(ctx, into[1], tips[record["branch"]]))]


def _joined(ctx: Context, one: str, two: str) -> str | None:
    """A commit that holds the work of both, only to compare with: no branch names it. None when the two conflict."""
    tree = _git(ctx, "merge-tree", "--write-tree", "--no-messages", one, two)
    if tree.returncode != 0:
        return None
    made = _git(ctx, "commit-tree", tree.stdout.strip(), "-p", one, "-p", two, "-m", "what a run starts from",
                env={**os.environ, **_JOINER})
    return made.stdout.strip() or None


def own_start(ctx: Context, record: dict, tip: str | None = None) -> str:
    """The commit this run's own change starts from: the one it was cut from, with all that its branch took in since, by a
    merge or a rebase, from a shared branch or another ticket's verified one. Whoever landed that answers for it. Only the
    run's own branch takes work in: while any other one is checked out the change starts where the run was cut, unless the
    caller names the tip to ask about."""
    start, mine = str(record.get("base_sha")), record.get("branch")
    if not _SHA.match(start):
        raise FactoryError("invalid_base", f"run '{record.get('ticket')}' has no valid hex base_sha; recreate the run with --base-sha")
    if tip is None and checked_out(ctx) != mine:
        return start
    tip = tip or "HEAD"
    refs = [f"{where}/{name}" for name in _names(ctx) if name != mine for where in ("refs/heads", "refs/remotes/origin")]
    refs += [f"refs/heads/{below['branch']}" for below in held(ctx, str(record.get("ticket")), tip) if below["branch"] != mine]
    for ref in refs:
        taken = _git(ctx, "merge-base", tip, ref).stdout.strip()
        if taken and not holds(ctx, start, taken):
            start = taken if holds(ctx, taken, start) else _joined(ctx, start, taken) or start
    return start


def start(ctx: Context, before: dict, head: str, apart: bool) -> str:
    """The commit a run begun on another run's branch starts from: that branch once its work is verified, else what it
    was cut from; the shared branch's tip when that holds it already. When pull requests are to stay apart: the shared
    branch's tip when it holds what that run was cut from, else that commit, never a branch that lags behind it."""
    base = str(before["base_sha"])
    stands = base if apart or before["phase"] not in VERIFIED else head
    into = shared(ctx)
    return into[1] if into and merged(ctx, into[1], stands) else stands


def below(ctx: Context, ticket: str, after: list[str]) -> str | None:
    """The branch tip that holds the verified work, not merged yet, of the tickets this one comes after. None when
    there is none; refused when no one of their branches holds all of it."""
    into = shared(ctx)
    tips = {}
    for record in filter(None, (runs.load(ctx, name) for name in after)):
        tip = _tip(ctx, f"refs/heads/{record.get('branch')}") if record.get("phase") in VERIFIED else None
        if tip and not (into and merged(ctx, into[1], tip)):
            tips[record["ticket"]] = tip
    top = [tip for tip in tips.values() if all(holds(ctx, tip, other) for other in tips.values())]
    if tips and not top:
        raise FactoryError("after_apart", f"ticket '{ticket}' comes after {', '.join(tips)}, whose verified work is on branches "
                           "that stand apart; merge them, or name the commit that holds them all with --base-sha")
    return top[0] if top else None


def newest(ctx: Context, branch: str | None, head: str) -> str:
    """HEAD, or the remote's tip when a shared branch is checked out that is only behind it, with no change of its own. An
    intent entry that no commit has yet, such as a strike's rule, is no such change: begin takes it along."""
    there = _tip(ctx, f"refs/remotes/origin/{branch}") if branch in _names(ctx) else None
    changed = _git(ctx, "status", "--porcelain", "--untracked-files=no", "--", ":/", ":(exclude).factory/intent").stdout.strip()
    if not there or changed or not holds(ctx, there, head):
        return head
    return there
