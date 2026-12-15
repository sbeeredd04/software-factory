"""Leaving merge-ready: the director's approval of one lane head, or a merge made outside land.

A run claimed unattended without authority.merge_integration stops at merge-ready (land.py) and
stays in integrate. Two ways move it on, both checked by `factory next` and `factory land`:

- `factory land ID --approve`, from the director's own shell, records a one-shot approval of the
  lane head that stopped at merge-ready. It is refused in an unattended process and denied by the
  guard in a marked session. The approval lives in .factory/autopilot/approvals.json, kernel
  state a lane cannot carry (land refuses it), holds only while the lane head is unchanged, and is
  cleared when the run lands.
- Landed externally: the integration branch already contains the lane head (someone merged it
  with a merge commit). Land then marks the run landed without merging. A squash or rebase merge
  does not contain the lane head, so it is not recognised.
"""

from __future__ import annotations

import argparse
import subprocess

from factory_cli import authority, project, runs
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


def approved(ctx: Context, ticket: str, head: str | None) -> bool:
    path = _path(ctx)
    if not head or not path.is_file():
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


def cleared(ctx: Context, record: dict, into: str) -> bool:
    """A merge-ready run may go on: approved for its lane head, or landed externally."""
    head = lane_head(record)
    return approved(ctx, record["ticket"], head) or contained(ctx, head, into)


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
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'")
    head = lane_head(record)
    if not authority.merge_ready(record) or not head:
        raise FactoryError("not_merge_ready", f"run '{ticket}' is in {record['phase']} and not at merge-ready; "
                           "only a verified run that land stopped at merge-ready can be approved")
    _update(ctx, lambda table: table.__setitem__(ticket, {"lane_head": head, "at": now()}))
    return {"ticket": ticket, "approved": True, "lane_head": head}


def clear(ctx: Context, ticket: str) -> None:
    if _path(ctx).is_file():
        _update(ctx, lambda table: table.pop(ticket, None))


def handle(args: argparse.Namespace, ctx: Context) -> dict:
    return approve(ctx, args.ticket)
