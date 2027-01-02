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
import shlex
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
    """Require the identified owner in a portable project. Preserve Claude's external renewals."""
    mine, theirs = me or host(), lock.get("host_session")
    if lock.get("portable"):
        return mine != theirs
    return bool(mine and theirs) and mine != theirs


def usable(lock: dict, session: str, worktree: str | None = None, lane: bool = False, me: str | None = None) -> bool:
    """Whether a session may use this claim: the one answer for the commands, factory next and the resume note. The label
    tells the workers of one Claude Code session apart; it never proves ownership to another one, since two sessions can
    pick the same. Another one may use the claim only in its own lane (a linked worktree), under any label: /clear changes
    the id, the lane stays."""
    if foreign(lock, me):
        # Only two identified sessions can represent a host restart in the same lane.
        return bool((me or host()) and lock.get("host_session") and lane and worktree is not None
                    and lock.get("worktree") == worktree)
    return lock.get("session") == session


def label(lock: dict | None, me: str | None) -> str | None:
    """The --session value of a claim that the Claude Code session me made: the name it was made under. None when me made none."""
    return str(lock["session"]) if lock and me and lock.get("host_session") == me and lock.get("session") else None


def labels(folder: Path, me: str) -> dict[str, str]:
    """{ticket: the --session value} of every claim that the Claude Code session me made."""
    found = {path.name[: -len(".lock")]: label(read_lock(folder, path.name[: -len(".lock")]), me)
             for path in sorted(folder.glob("[!.]*.lock"))}
    return {ticket: name for ticket, name in found.items() if name}


def refusal(lock: dict, ticket: str, session: str) -> FactoryError:
    """Whose the claim is, and what this session can do: pass the name it claimed under, take over what ran out, or work elsewhere."""
    until, me = lock["lease_until"], shlex.quote(session)
    if expired(lock):
        why = f"run '{ticket}' was claimed by another session until {until}; factory run claim {ticket} --session {me} takes it over"
    elif label(lock, host()):
        why = (f"this Claude Code session claimed run '{ticket}' under another name: to go on with it pass --session "
               f"{shlex.quote(label(lock, host()))}, else pick another ticket with factory next --session {me}")
    else:
        why = f"run '{ticket}' is claimed by another session until {until}; pick another ticket with factory next --session {me}"
    return FactoryError("claimed_by_other", why)


def check_session(folder: Path, ticket: str, session: str, worktree: str | None = None, lane: bool = False) -> None:
    """Refuse a write unless the claim is this session's own. One that ran out is still its own while nobody took it over."""
    lock = read_lock(folder, ticket)
    if lock is None:
        raise FactoryError("not_claimed", f"run '{ticket}' is not claimed; run `factory run claim {ticket} --session {session}` first")
    if not usable(lock, session, worktree, lane):
        raise refusal(lock, ticket, session)


def take(folder: Path, ticket: str, session: str, minutes: int,
         unattended: bool = False, worktree: str | None = None, lane: bool = False,
         *, portable: bool = False, tracked: dict | None = None) -> tuple[str, dict, dict]:
    """Claim, renew your own claim, or take over an expired one; call under record_lock.

    An unattended claim says so, and a renewal by the same session keeps it: land reads it, so
    a later command under another session id cannot turn the run attended.
    A claim this session may not use (usable) is never renewed: while live it is claimed_by_other, once expired it is
    taken over.
    Returns the event, its path-free detail and the new claim.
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
    if portable or (renewing and existing.get("portable")):
        new["portable"] = True
    detail = {"session": session, "previous": None}
    if renewing:
        # The live lock is the only place that still has the prior host and checkout together.
        if (not expired(existing) and parse_time(new["lease_until"]) >= parse_time(existing["lease_until"])
                and {**existing, "lease_until": new["lease_until"]} == new):
            detail["lease_only"] = True
            if tracked == {k: v for k, v in existing.items() if k != "worktree"}:
                detail.update(lease_from=existing["lease_until"], lease_to=new["lease_until"])
        atomic_write(lock_path(folder, ticket), dumps(new))
        return "renewed", detail, new
    event = "claimed"
    if existing is not None:
        if not expired(existing):
            raise refusal(existing, ticket, session)
        lock_path(folder, ticket).unlink(missing_ok=True)
        event, detail["previous"] = "taken_over", existing.get("session")
    if not create_lock(folder, ticket, new):
        raise FactoryError("claimed_by_other", f"run '{ticket}' was claimed by another session first")
    return event, detail, new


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
