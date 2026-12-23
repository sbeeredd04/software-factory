"""Claim locks and the per-record write lock for run records (ARCHITECTURE.md AD-8).

A claim is runs/<id>.lock holding {session, lease_until} and, when the claiming command ran
inside a Claude Code session, host_session: that session's CLAUDE_CODE_SESSION_ID (the id the
Stop hook receives as session_id), kept across renewals, and worktree: the checkout the claim
was made from, since the session id changes on /clear and may on --continue. It is created by linking a
fully written temp file into place, so the create is exclusive and no reader ever
sees an empty lock. Every read-modify-write of a run record holds an flock on
runs/.<id>.write.lock, which serializes claims, takeovers and record changes, so two
sessions can never both take over one expired claim. Ticket ids start with a letter
or digit, so the dot-prefixed write lock never collides with a claim lock.
"""

from __future__ import annotations

import hashlib
import json
import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from pathlib import Path

from factory_cli.common import FactoryError, atomic_write, dumps, file_lock, now, parse_time

EPOCH = "1970-01-01T00:00:00Z"


def lock_path(folder: Path, ticket: str) -> Path:
    return folder / f"{ticket}.lock"


def write_lock_path(folder: Path, ticket: str) -> Path:
    return folder / f".{ticket}.write.lock"


@contextmanager
def record_lock(folder: Path, ticket: str) -> Iterator[None]:
    """Hold the record's write lock for the block."""
    with file_lock(write_lock_path(folder, ticket)):
        yield


def read_lock(folder: Path, ticket: str) -> dict | None:
    """The claim, or None when unclaimed; an unreadable claim counts as long expired."""
    try:
        lock = json.loads(lock_path(folder, ticket).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (json.JSONDecodeError, UnicodeDecodeError):
        lock = None
    if not isinstance(lock, dict) or not isinstance(lock.get("lease_until"), str):
        return {"session": None, "lease_until": EPOCH}
    return lock


def expired(lock: dict) -> bool:
    try:
        return parse_time(lock["lease_until"]) <= parse_time(now())
    except ValueError:
        return True


def lease_until(minutes: int) -> str:
    until = parse_time(now()) + timedelta(minutes=minutes)
    return until.isoformat().replace("+00:00", "Z")


def create_lock(folder: Path, ticket: str, claim_doc: dict) -> bool:
    """Exclusive create of a fully written lock; False when a lock already exists."""
    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=f".{ticket}.", suffix=".claim.tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(dumps(claim_doc))
        os.link(tmp, lock_path(folder, ticket))
    except FileExistsError:
        return False
    finally:
        Path(tmp).unlink(missing_ok=True)
    return True


def host() -> str | None:
    """This process's Claude Code session id, or None outside a session."""
    return os.environ.get("CLAUDE_CODE_SESSION_ID") or None


def foreign(lock: dict, me: str | None = None) -> bool:
    """The claim was made from another Claude Code session: this one and the claim both name theirs, and they differ."""
    mine, theirs = me or host(), lock.get("host_session")
    return bool(mine and theirs) and mine != theirs


def usable(lock: dict, session: str, worktree: str | None = None, lane: bool = False, me: str | None = None) -> bool:
    """Whether a session may use this claim: the one answer for the commands, factory next and the resume note. In the
    claim's own lane (a linked worktree) every session may, since /clear changes the id and the lane stays. Elsewhere the
    Claude Code session that made it may, whatever --session label it passes: two sessions can pick the same label, so the
    label decides only where one of the two has no such id."""
    if lane and worktree is not None and lock.get("worktree") == worktree:
        return True
    if (me or host()) and lock.get("host_session"):
        return not foreign(lock, me)
    return lock.get("session") == session


def check_session(folder: Path, ticket: str, session: str, worktree: str | None = None, lane: bool = False) -> None:
    """Refuse a write unless `session` holds a live claim on the ticket, made from this Claude Code session."""
    lock = read_lock(folder, ticket)
    if lock is None:
        raise FactoryError("not_claimed", f"run '{ticket}' is not claimed; run `factory run claim {ticket} --session ...` first")
    if not usable(lock, session, worktree, lane):
        raise FactoryError("claimed_by_other", f"run '{ticket}' is claimed by another session; pick another ticket with factory next --session {session}")
    if expired(lock):
        raise FactoryError("lease_expired", f"your lease on run '{ticket}' expired; run `factory run claim` again to renew it")


def take(folder: Path, ticket: str, session: str, minutes: int,
         unattended: bool = False, worktree: str | None = None, lane: bool = False) -> tuple[str, str | None, dict]:
    """Claim, renew your own claim, or take over an expired one; call under record_lock.

    An unattended claim says so, and a renewal by the same session keeps it: land reads it, so
    a later command under another session id cannot turn the run attended.
    A claim this session may not use (usable) is never renewed: while live it is claimed_by_other, once expired it is
    taken over.
    Returns (event, previous session, new claim).
    """
    new: dict = {"session": session, "lease_until": lease_until(minutes)}
    existing = read_lock(folder, ticket)
    renewing = existing is not None and usable(existing, session, worktree, lane) and (
        existing.get("session") == session or not expired(existing))
    if unattended or (renewing and existing.get("unattended") is True):
        new["unattended"] = True
    place = worktree or (existing.get("worktree") if renewing else None)
    if place:
        new["worktree"] = place  # the checkout that claimed: a later session id working there owns it
    current = host() or (existing.get("host_session") if renewing else None)
    if current:
        new["host_session"] = current
    if renewing:
        atomic_write(lock_path(folder, ticket), dumps(new))
        return "renewed", None, new
    event, previous = "claimed", None
    if existing is not None:
        if not expired(existing):
            raise FactoryError("claimed_by_other", f"run '{ticket}' is claimed until {existing['lease_until']}; pick another ticket or wait")
        lock_path(folder, ticket).unlink(missing_ok=True)
        event, previous = "taken_over", existing.get("session")
    if not create_lock(folder, ticket, new):
        raise FactoryError("claimed_by_other", f"run '{ticket}' was claimed by another session first")
    return event, previous, new


def expire_host(folder: Path, host: str) -> list[str]:
    """End the lease of every live claim made from the Claude Code session host, a launch the waker saw die, so
    the next session takes those runs over at once instead of waiting out the lease. Each under its record lock."""
    ended: list[str] = []
    for path in sorted(folder.glob("*.lock")) if host and folder.is_dir() else []:
        ticket = path.name[: -len(".lock")]
        if ticket.startswith("."):
            continue  # a record's write lock
        with record_lock(folder, ticket):
            lock = read_lock(folder, ticket)
            if lock and lock.get("host_session") == host and not expired(lock):
                atomic_write(lock_path(folder, ticket), dumps({**lock, "lease_until": EPOCH}))
                ended.append(ticket)
    return ended


_HELD: set[str] = set()


@contextmanager
def checkout_lock(folder: Path, worktree: str) -> Iterator[None]:
    """Serialize claims made from one checkout, from the occupancy check through the claim.
    Re-entrant in one process (begin holds it around run claim); always taken outside a record lock."""
    path = folder / f".checkout-{hashlib.sha256(worktree.encode()).hexdigest()[:16]}.write.lock"
    if str(path) in _HELD:
        yield
        return
    with file_lock(path):
        _HELD.add(str(path))
        try:
            yield
        finally:
            _HELD.discard(str(path))


def occupants(folder: Path, ticket: str, worktree: str) -> list[tuple[str, dict]]:
    """Other tickets' live claims made from this checkout by another Claude Code session."""
    found: list[tuple[str, dict]] = []
    for path in sorted(folder.glob("*.lock")) if folder.is_dir() else []:
        other = path.name[: -len(".lock")]
        if other.startswith(".") or other == ticket:
            continue  # a write lock, or the ticket itself (renew and takeover have their own rules)
        lock = read_lock(folder, other)
        if lock and lock.get("worktree") == worktree and not expired(lock) and foreign(lock):
            found.append((other, lock))
    return found


def sticky(record: dict, unattended: bool) -> bool:
    """Whether a claim on this run is unattended: once one was, the run record keeps `unattended`
    for good, so a release and re-claim, an expired takeover or an unmark cannot clear it."""
    if unattended:
        record["unattended"] = True
    return record.get("unattended") is True


def drop(folder: Path, ticket: str, session: str, worktree: str | None = None, lane: bool = False) -> None:
    """Remove the caller's own claim; call under record_lock."""
    lock = read_lock(folder, ticket)
    if lock is None:
        raise FactoryError("not_claimed", f"run '{ticket}' is not claimed")
    if not usable(lock, session, worktree, lane):
        raise FactoryError("claimed_by_other", f"run '{ticket}' is claimed by another session; release only your own claims")
    lock_path(folder, ticket).unlink(missing_ok=True)
