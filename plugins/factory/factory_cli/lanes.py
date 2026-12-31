"""Lanes: linked worktrees that share the main checkout's factory state (ARCHITECTURE.md AD-4, AD-5).

Approved by the director, 2026-12-13. A lane runs git, tests and examples in its own checkout
(Context.project), while runs, claims, tickets, features, intent and config live in the main
worktree's .factory/ (Context.home, resolved by common.state_home). Claims stay exclusive
across lanes because there is one runs/ folder: a claim is an exclusive create there and every
record change holds that record's flock.

Frozen examples are hashed in the shared ticket folder, but their run lines name
.factory/tickets/<id>/... relative to the checkout they run in. mirrored() places the shared,
hashed bytes at that path in the lane for the run and removes what it placed. A lane copy that
exists and differs (a stale committed copy) is refused, so a lane never runs bytes the lock
did not hash.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Iterable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from factory_cli import runs, tickets
from factory_cli.common import Context, FactoryError, shown


def _place(ctx: Context, ticket: str, placed: list[Path], made: list[Path]) -> None:
    shared = tickets.ticket_dir(ctx, ticket)
    local = ctx.local_state / "tickets" / ticket
    have = tickets.hash_examples(local)
    for rel, digest in tickets.hash_examples(shared).items():
        target = local / rel
        if rel in have:
            if have[rel] != digest:
                raise FactoryError(
                    "lane_copy_differs",
                    f"{shown(ctx, target)} differs from the frozen example {shown(ctx, shared / rel)}; "
                    "merge the integration branch into this lane so its copy matches, then verify again",
                )
            continue
        if target.exists() or target.is_symlink():
            raise FactoryError("lane_copy_differs", f"{shown(ctx, target)} is in the way of a frozen example")
        parent = target.parent
        while not parent.exists():
            made.append(parent)
            parent = parent.parent
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(shared / rel, target)
        placed.append(target)


@contextmanager
def mirrored(ctx: Context, ticket_ids: Iterable[str]) -> Iterator[None]:
    """In a lane, the shared frozen examples of ticket_ids at their .factory/ path for the block."""
    if not ctx.lane:
        yield
        return
    placed: list[Path] = []
    made: list[Path] = []
    try:
        for ticket in ticket_ids:
            _place(ctx, ticket, placed, made)
        yield
    finally:
        for path in placed:
            path.unlink(missing_ok=True)
        for folder in sorted(made, key=lambda p: len(p.parts), reverse=True):
            with suppress(OSError):
                folder.rmdir()


def landing_receipt(record: dict | None) -> dict:
    """The latest landed event for the current pass, if one has been recorded."""
    history = (record or {}).get("history") or []
    for entry in reversed(history[runs._last_pass(history) + 1:]):
        if entry.get("event") == "landed":
            return runs._detail(entry)
    return {}


def _in_history(project: Path, sha: str) -> bool:
    proc = subprocess.run(["git", "-C", str(project), "merge-base", "--is-ancestor", sha, "HEAD"],
                          capture_output=True, text=True)
    return proc.returncode == 0


def split_landed(ctx: Context, active: list[str]) -> tuple[list[str], list[str]]:
    """(in this checkout's history, landed after it was cut) among done tickets.

    A done run with no `landed` event (finished in one checkout) counts as in. A ticket that
    landed after this checkout was cut is not in its tree, so its examples are left to land,
    which runs them on the merged tree.
    """
    inside: list[str] = []
    later: list[str] = []
    for ticket in active:
        receipt = landing_receipt(runs.load(ctx, ticket))
        merge = receipt.get("merge")
        if not merge or _in_history(ctx.project, merge):
            inside.append(ticket)
            continue
        # A local receipt can name a containing tip observed well after this checkout was cut.
        head = receipt.get("lane_head")
        contained = (receipt.get("already") and receipt.get("external") and not receipt.get("pr")
                     and head and _in_history(ctx.project, head))
        (inside if contained else later).append(ticket)
    return inside, later
