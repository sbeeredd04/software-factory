"""Leaving merge-ready: the director's approval of one lane head, or a merge made outside land.

A run claimed unattended without authority.merge_integration stops at merge-ready (land.py) and
stays in integrate. Two ways move it on, both checked by `factory next` and `factory land`:

- `factory land ID --approve`, from the director's own shell, records a one-shot approval of the
  lane head that stopped at merge-ready; `land --remote` then merges its pull request (unattended
  landing is remote-only, remote_only(), so a local land refuses with remote_required, and with no
  remote there is nothing to approve). It is refused in an unattended process, without a
  terminal on stdin, and while autopilot is active (active()); the guard denies it in a marked
  session. An approval also counts only while autopilot is not active, so a marked session that
  drops its session id cannot approve its own merge and land it: while autopilot runs, the
  director approves by merging (the pull request on GitHub, or a merge commit locally), which
  land records as landed externally. Neither check is a hard gate: no local check stops a
  determined agent running as the same user on the same host. The gate is branch protection
  with an agent token that has no admin and no workflow permission (remote.py). The approval lives in .factory/autopilot/approvals.json, kernel
  state a lane cannot carry (land refuses it), holds only while the lane head is unchanged, and is
  cleared when the run lands.
- Landed externally: the integration branch already contains the lane head (someone merged it
  with a merge commit). Land then marks the run landed without merging. For a remote-only run in
  a project with a remote only the remote's branch counts (cleared(), remote.land). A squash or rebase merge
  does not contain the lane head, so it is not recognised.
"""

from __future__ import annotations

import argparse
import os
import subprocess

from factory_cli import authority, autopilot, claims, project, runs, setup_commit, unmerged
from factory_cli.common import Context, FactoryError, file_lock, now, read_json, write_json

STORE = ("autopilot", "approvals.json")


def _path(ctx: Context):
    return ctx.state.joinpath(*STORE)


def lane_head(record: dict) -> str | None:
    """The lane head named by the run's latest merge_ready event."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == "merge_ready":
            return (entry.get("detail") or {}).get("lane_head")
    return None


def active(ctx: Context, ignore: str | None = None) -> bool:
    """Autopilot is active: this process is unattended, any session is marked (an unreadable store
    counts), or another run holds an unexpired unattended claim. Never raises."""
    if os.environ.get("FACTORY_UNATTENDED") == "1":
        return True
    try:
        if autopilot.marked(ctx):
            return True
    except (FactoryError, OSError):
        return True
    folder = runs.runs_dir(ctx)
    for path in sorted(folder.glob("*.lock")) if folder.is_dir() else []:
        if path.name.startswith(".") or path.stem == ignore:
            continue
        lock = claims.read_lock(folder, path.stem) or {}
        if lock.get("unattended") is True and not claims.expired(lock):
            return True
    return False


def remote_only(ctx: Context, ticket: str) -> bool:
    """Unattended landing is remote-only: this process or session is unattended, any session is
    marked (an unreadable store counts), or the run or its claim was ever unattended. Never raises."""
    if project.unattended(ctx):
        return True
    try:
        if autopilot.marked(ctx):
            return True
        record = runs.load(ctx, ticket) or {}
        lock = claims.read_lock(runs.runs_dir(ctx), ticket) or {}
    except (FactoryError, OSError):
        return True
    return record.get("unattended") is True or lock.get("unattended") is True


def has_remote(ctx: Context) -> bool:
    """The checkout has a git remote; an unreadable answer counts as one."""
    proc = subprocess.run(["git", "-C", str(ctx.project), "remote"], capture_output=True, text=True)
    return proc.returncode != 0 or bool(proc.stdout.strip())


def approved(ctx: Context, ticket: str, head: str | None) -> bool:
    """The director approved this lane head, and autopilot is not active (the run's own claim aside)."""
    path = _path(ctx)
    if not head or not path.is_file() or active(ctx, ignore=ticket):
        return False
    try:
        entry = read_json(path).get("approvals", {}).get(ticket)
    except (FactoryError, OSError, AttributeError):
        return False
    return isinstance(entry, dict) and entry.get("lane_head") == head


def contained(ctx: Context, head: str | None, into: str) -> bool:
    """True when branch into already holds head: merged outside land."""
    if not head:
        return False
    proc = subprocess.run(["git", "-C", str(ctx.project), "merge-base", "--is-ancestor", head, f"refs/heads/{into}"],
                          capture_output=True, text=True)
    return proc.returncode == 0


def cleared(ctx: Context, record: dict, tips: setup_commit.Branches) -> bool:
    """A merge-ready run may go on now. A remote-only run with a remote goes on with the grant or an
    approval, and the server decides (a pull request merged on GitHub is tended by pr_tend); with no
    remote only the director's merge commit moves it, grant or not. Any other run: the grant, an
    approval, or a lane head the integration branch holds. Where the kernel merges nothing (unmerged.lands), neither the
    grant nor an approval moves it: only a person's merge does."""
    ticket, head = record["ticket"], lane_head(record)
    into = unmerged.into(ctx, tips)[0]
    allowed = unmerged.lands(ctx, tips) and (authority.merge_allowed(ctx, record) or approved(ctx, ticket, head))
    if remote_only(ctx, ticket):
        return allowed if has_remote(ctx) else contained(ctx, head, into)
    return allowed or contained(ctx, head, into)


def _update(ctx: Context, change) -> None:
    path = _path(ctx)
    path.parent.mkdir(parents=True, exist_ok=True)
    with file_lock(path.parent / ".approvals.lock"):
        data = read_json(path) if path.is_file() else {"schema": 1, "approvals": {}}
        change(data.setdefault("approvals", {}))
        write_json(path, data)


def approve(ctx: Context, ticket: str) -> dict:
    """Record the director's approval of the lane head at merge-ready. The caller is attended."""
    ticket = runs._check_ticket(ticket)
    if project.unattended(ctx):
        raise FactoryError("approve_refused", "an unattended session cannot approve a merge; approvals are the "
                           "director's, given from a shell that is not an autopilot session")
    autopilot.require_terminal("approve_refused", "land --approve")
    if active(ctx, ignore=ticket):
        raise FactoryError("autopilot_active", "autopilot is active (a marked session, an unattended process or "
                           "an unattended claim), so an approval would not count: merge the pull request on GitHub "
                           "(with no remote, the lane with a merge commit), and land records it as landed externally; or "
                           "stop autopilot and unmark its sessions (factory autopilot unmark ID) first")
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    head = lane_head(record)
    if not authority.merge_ready(record) or not head:
        raise FactoryError("not_merge_ready", f"run '{ticket}' is in {record['phase']} and not at merge-ready; "
                           "only a verified run that land stopped at merge-ready can be approved")
    if not unmerged.lands(ctx):
        raise FactoryError("no_integration_branch", f"the kernel merges nothing into the branch this repository starts from, "
                           f"so an approval would move nothing: merge the pull request of '{ticket}' yourself, and factory "
                           "land --remote then records it as landed")
    if remote_only(ctx, ticket) and not has_remote(ctx):
        raise FactoryError("remote_required", f"run '{ticket}' was claimed unattended, so it lands only through a "
                           "pull request, and this project has no remote: merge the lane with a merge commit "
                           "and land records it as landed externally")
    _update(ctx, lambda table: table.__setitem__(ticket, {"lane_head": head, "at": now()}))
    return {"ticket": ticket, "approved": True, "lane_head": head}


def clear(ctx: Context, ticket: str) -> None:
    if _path(ctx).is_file():
        _update(ctx, lambda table: table.pop(ticket, None))


def handle(args: argparse.Namespace, ctx: Context) -> dict:
    return approve(ctx, args.ticket)
