"""Opt-in early lease expiry for a local worker with a lifetime file lock.

The worker holds an exclusive flock on its claim file *before* attaching. A hard link
to that exact inode is the witness. Every renewal and takeover atomically replaces
the claim, so an old witness can never expire its successor, even with a frozen clock.
No watcher process, PID inference, launch, takeover or change of phase.
"""

from __future__ import annotations

import argparse
import os
import re
import stat
import uuid
from contextlib import suppress
from pathlib import Path

from factory_cli import claims, runs
from factory_cli.common import Context, FactoryError, fcntl, write_json


def _refuse(reason: str) -> FactoryError:
    return FactoryError("recovery_refused", reason)


def _held(fd: int) -> bool:
    """Whether a different open file description currently owns the lifetime lock."""
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    return False  # keep this exclusive probe until the descriptor closes


def _markers(path: Path, ticket: str) -> list[Path]:
    return [p for p in path.parent.glob(f".{ticket}.*.guard")
            if re.fullmatch(rf"\.{re.escape(ticket)}\.[a-f0-9]{{32}}\.guard", p.name)]


def _bind(path: Path, ticket: str, fd: int, probe: int, markers: list[Path]) -> str:
    if fd < 3 or not os.path.samestat(os.fstat(fd), os.fstat(probe)):
        raise _refuse("Pass the worker's open claim descriptor.")
    if not _held(probe) or _held(fd):
        raise _refuse("The worker must already hold the exclusive lock and keep it through its last write.")
    # Remove only stale witnesses for this ticket. Bind once per live claim.
    for old in markers:
        if os.path.samestat(old.lstat(), os.fstat(probe)):
            raise _refuse("The current claim is already watched.")
        old.unlink()
    if os.fstat(probe).st_nlink != 1:
        raise _refuse("Unexpected link to this claim. Keep the lease.")
    generation = uuid.uuid4().hex
    os.link(path, path.with_name(f".{ticket}.{generation}.guard"), follow_symlinks=False)
    return generation


def _recover(args: argparse.Namespace, ctx: Context, record: dict, path: Path, lock: dict | None) -> dict:
    ticket = args.ticket
    changing = args.watch is not None or args.expire is not None
    jobs = runs.job_summary(record)["active"]
    report = {"ticket": ticket, "phase": record["phase"], "lease_until": lock.get("lease_until") if lock else None,
              "pending_jobs": jobs}

    def state(status: str, action: str, **extra) -> dict:
        return {**report, "status": status, "next": action, **extra}

    if record["phase"] in runs.IDLE or lock is None or claims.expired(lock):
        if changing:
            raise _refuse("Recovery needs an active run with a live claim.")
        if record["phase"] in runs.IDLE:
            return state("idle", "Respect the run phase and any outstanding decision.")
        return state("unclaimed" if lock is None else "expired", "Use normal claim checks before resuming.")
    if changing:
        runs._require_host(ctx)
        if lock.get("worktree") != str(ctx.project.resolve()):
            raise _refuse("Use the checkout that owns the claim.")
    if fcntl is None or not stat.S_ISREG(path.lstat().st_mode):
        raise FactoryError("recovery_unavailable", "This claim needs a regular local file supporting flock.")
    markers = _markers(path, ticket)
    with path.open("rb") as handle:
        probe = handle.fileno()
        if args.watch is not None:
            if not claims.host() or claims.host() != lock.get("host_session") or not args.session or args.session != lock.get("session"):
                raise _refuse("Only the exact claiming host and session may attach a watch.")
            generation = _bind(path, ticket, args.watch, probe, markers)
            return state("held", "Keep the descriptor locked through the last writer.", watch_id=generation)
        bound = [m for m in markers if os.path.samestat(m.lstat(), os.fstat(probe))]
        if len(bound) != 1 or os.fstat(probe).st_nlink != 2:
            if changing:
                raise _refuse("No unambiguous watch for this claim. Keep the lease.")
            return state("unwatched", "Worker state unknown. Respect the lease.")
        generation = bound[0].name.split(".")[-2]
        if changing and args.expire != generation:
            raise _refuse("The observed watch no longer matches this claim.")
        if _held(probe):
            if changing:
                raise _refuse("A writer still holds the watch. Keep the lease.")
            return state("held", "A writer still holds the watch.", watch_id=generation)
        if jobs:
            if changing:
                raise _refuse("A job is unresolved. Check its result before resuming.")
            return state("pending_jobs", "Check the outstanding jobs. Keep the lease.", watch_id=generation)
        if not changing:
            return state("released", "The lifetime lock ended. Expire this watch before a normal claim.", watch_id=generation)
        # Same record lock and expiry convention as the waker. The normal claim
        # path still checks occupancy, fuel and sticky unattended status.
        write_json(path, {**lock, "lease_until": claims.EPOCH})
        # Expiry is already durable. An orphan link no longer matches the
        # replaced claim and a later bind can clean it up.
        with suppress(OSError):
            bound[0].unlink(missing_ok=True)
        return state("expired", "Use normal claim checks before resuming.", lease_until=claims.EPOCH)


def _command(args: argparse.Namespace, ctx: Context) -> dict:
    path = runs.lock_path(ctx, args.ticket)
    try:
        with runs._open_record(ctx, args.ticket) as record:
            return _recover(args, ctx, record, path, claims.read_lock(path.parent, args.ticket))
    except OSError as exc:
        raise FactoryError("recovery_unavailable", "Cannot establish the local watch. Check the claim and filesystem.") from exc


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("recovery", help="inspect a worker lifetime lock or expire its exact released lease")
    parser.add_argument("ticket")
    parser.add_argument("--session", help="the claiming session, required to attach")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--watch", type=int, metavar="FD", help="attach the worker's already locked claim descriptor")
    action.add_argument("--expire", metavar="WATCH_ID", help="expire this watched claim only after the last writer exits")
    parser.set_defaults(func=_command)
