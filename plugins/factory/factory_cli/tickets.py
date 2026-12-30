"""Frozen acceptance examples (ARCHITECTURE.md AD-7): freeze, verify-lock, and the guard's path test.

A ticket lives at .factory/tickets/<id>/ with examples/ and, once frozen, examples.lock
shaped {"schema": 1, "kind": "feature", "files": {"<relpath>": "<sha256>"}}. Paths in the lock are
relative to the ticket directory, POSIX style, for example "examples/accept-basic.md". "red_at_freeze"
keeps how each example failed in freeze's trial run; a spike is judged by it. "kind" is the ticket's
at the freeze: it says how verify judges the examples, whatever ticket.md says later.

ticket.md frontmatter may carry `kind: feature|bug|refactor|spike` (default feature) and
`after: [id, ...]`, the tickets whose runs must be done first (ARCHITECTURE.md AD-5, AD-16).
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import Any

from factory_cli import binding, runs
from factory_cli.context import parse_frontmatter
from factory_cli.common import Context, FactoryError, read_json, shown, write_json

LOCK_NAME = "examples.lock"
EXAMPLES = "examples"
NO_REJECT = "NO_REJECT.md"
LOCK_SCHEMA = 1
TICKET_FILE = "ticket.md"
KINDS = ("feature", "bug", "refactor", "spike")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def _valid_id(ticket: str) -> bool:
    return bool(_ID_RE.fullmatch(ticket)) and ".." not in ticket


def validate_id(ticket: str) -> str:
    """Accept letters, digits, '-', '_' and '.', starting with a letter or digit."""
    if not _valid_id(ticket):
        raise FactoryError(
            "invalid_ticket", f"ticket id {ticket!r} must use letters, digits, - _ . only",
        )
    return ticket


def tickets_root(ctx: Context) -> Path:
    return ctx.state / "tickets"


def roots(ctx: Context) -> list[Path]:
    """The shared tickets folder, and in a lane also the lane's own (committed) copy."""
    shared = tickets_root(ctx)
    return [shared, ctx.local_state / "tickets"] if ctx.lane else [shared]


def ticket_dir(ctx: Context, ticket: str) -> Path:
    return tickets_root(ctx) / validate_id(ticket)


def lock_path(ctx: Context, ticket: str) -> Path:
    return ticket_dir(ctx, ticket) / LOCK_NAME


def lock_id(ctx: Context, ticket: str) -> str | None:
    """What names the lock in this tree: a digest of examples.lock. None when the ticket is not frozen here."""
    path = lock_path(ctx, ticket)
    return _sha256(path) if path.is_file() else None


def require_lock(ctx: Context, record: dict) -> None:
    """Refuse to judge a run while the tree lacks the lock its examples were frozen with (binding.judged_by): put away,
    left on another branch or deleted, the ticket would pass for one that was never frozen."""
    ticket = record["ticket"]
    held, here = binding.judged_by(record), lock_id(ctx, ticket)
    if held in (None, here):
        return
    what = "is not in this tree" if here is None else "in this tree is another one"
    raise FactoryError("ticket_missing", f"run '{ticket}' is judged by the examples that were frozen for it, and their {LOCK_NAME} "
                       f"{what}. Bring {shown(ctx, ticket_dir(ctx, ticket))} back as it was frozen, out of the stash it was put "
                       "into (git stash list) or from the branch or copy that has it, then run the command again. If nothing has "
                       "it any more, park the run with that as its question. Nothing was judged and no attempt is spent")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_examples(base: Path) -> dict[str, str]:
    """Map every file under base/examples/ to its sha256, keyed relative to base.

    Python bytecode caches are skipped: running an example with pytest writes them.
    """
    examples = base / EXAMPLES
    if not examples.is_dir():
        return {}
    return {
        path.relative_to(base).as_posix(): _sha256(path)
        for path in sorted(examples.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }


def is_example(path: Path) -> bool:
    """accept-*, reject-*, accept_* or reject_*; NO_REJECT.md and helper files are not examples."""
    return path.name.startswith(("accept-", "reject-", "accept_", "reject_"))


def cases(ctx: Context, ticket: str) -> list[Path]:
    """The examples that freeze, verify and regress run. A helper beside them is locked with them and never run alone."""
    base = ticket_dir(ctx, ticket)
    return [base / rel for rel in sorted(hash_examples(base)) if is_example(base / rel)]


def _locked(ctx: Context, ticket: str, key: str) -> Any:
    path = lock_path(ctx, ticket)
    lock = read_json(path) if path.is_file() else None
    return lock.get(key) if isinstance(lock, dict) else None


def red_at_freeze(ctx: Context, ticket: str) -> dict[str, str]:
    """How each example failed when it was frozen, by its path in the ticket; empty for a lock that did not keep it."""
    found = _locked(ctx, ticket, "red_at_freeze")
    return found if isinstance(found, dict) else {}


def judged_as(ctx: Context, ticket: str) -> str | None:
    """The kind that says how the ticket's work is judged: the one its examples were frozen with, since ticket.md stays open to
    edits; else, and for a lock that did not keep it, the one in ticket.md. None when that cannot be read."""
    try:
        return _locked(ctx, ticket, "kind") or meta(ctx, ticket)["kind"]
    except FactoryError:
        return None


def _check_cases(ticket: str, files: dict[str, str]) -> None:
    names = [Path(rel).name for rel in files]
    if not any(name.startswith("accept-") for name in names):
        raise FactoryError(
            "missing_examples", f"ticket {ticket} needs at least one accept-* example before freeze",
        )
    if not any(name.startswith("reject-") for name in names) and NO_REJECT not in names:
        raise FactoryError(
            "missing_examples",
            f"ticket {ticket} needs a reject-* example, or {NO_REJECT} stating why there is none",
        )


def _check_refreeze(ctx: Context, ticket: str) -> None:
    record = runs.load(ctx, ticket)
    if record is None or record.get("phase") == "intake":
        return
    require_lock(ctx, record)  # frozen for this run, and that lock is out of the tree: no other one takes its place
    if not lock_path(ctx, ticket).exists():
        return
    raise FactoryError(
        "already_frozen",
        f"ticket {ticket} is frozen and its run is in phase {record.get('phase')!r}; "
        "changing examples takes a new intent entry and a new intake, or, before the first change to the code, factory freeze "
        f"{ticket} --undo",
    )


def _parse_after(ticket: str, raw: str) -> list[str]:
    """`[a, b]` or empty; anything else is invalid_after."""
    text = raw.strip()
    if not text:
        return []
    if not (text.startswith("[") and text.endswith("]")):
        raise FactoryError(
            "invalid_after", f"ticket {ticket}: after must be a list such as [a, b], got {raw!r}",
        )
    ids = [part.strip().strip("'\"") for part in text[1:-1].split(",")]
    ids = [dep for dep in ids if dep]
    bad = [dep for dep in ids if not _valid_id(dep)]
    if bad:
        raise FactoryError("invalid_after", f"ticket {ticket}: after names invalid ticket ids {bad}")
    if ticket in ids:
        raise FactoryError("invalid_after", f"ticket {ticket}: after cannot name the ticket itself")
    return ids


def meta(ctx: Context, ticket: str) -> dict[str, Any]:
    """{kind, after} from ticket.md frontmatter; defaults when the file or keys are absent."""
    path = ticket_dir(ctx, ticket) / TICKET_FILE
    fields: dict[str, str] = {}
    if path.is_file():
        try:
            fields, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise FactoryError("invalid_ticket", f"{path}: {exc}") from exc
    kind = fields.get("kind", "").strip() or "feature"
    if kind not in KINDS:
        raise FactoryError(
            "invalid_kind", f"ticket {ticket}: kind {kind!r} is not one of {', '.join(KINDS)}",
        )
    return {"kind": kind, "after": _parse_after(ticket, fields.get("after", ""))}


def show(ctx: Context, ticket: str) -> dict[str, Any]:
    """The ticket's kind, after and whether it is frozen."""
    if not ticket_dir(ctx, ticket).is_dir():
        raise FactoryError("not_found", f"ticket {ticket} has no directory under .factory/tickets/")
    said = meta(ctx, ticket)
    return {"ticket": ticket, **said, "kind": judged_as(ctx, ticket), "frozen": lock_path(ctx, ticket).is_file()}


def freezable(ctx: Context, ticket: str) -> dict[str, str]:
    """The hashes to freeze. Refuses an invalid kind or after, a missing example and a run that is past intake."""
    base = ticket_dir(ctx, ticket)
    meta(ctx, ticket)
    if not (base / EXAMPLES).is_dir():
        raise FactoryError("not_found", f"ticket {ticket} has no {EXAMPLES}/ directory")
    files = hash_examples(base)
    _check_cases(ticket, files)
    _check_refreeze(ctx, ticket)
    return files


def freeze(ctx: Context, ticket: str, red: dict[str, str] | None = None, *, baseline: str | None = None) -> dict[str, Any]:
    """Hash examples/ and write examples.lock. The command runs them first (freeze_check.py) and passes how each failed.
    A run that exists notes the lock it is judged by from here on; one that begins later notes it then (runs.create)."""
    files = freezable(ctx, ticket)
    seen = {} if red is None else {"red_at_freeze": red}
    kind = meta(ctx, ticket)["kind"]
    write_json(ticket_dir(ctx, ticket) / LOCK_NAME, {"schema": LOCK_SCHEMA, "kind": kind, "files": files, **seen})
    if runs.load(ctx, ticket) is not None:
        detail = {"lock": lock_id(ctx, ticket)}
        if baseline:
            detail["base_sha"] = baseline
        runs.note(ctx, ticket, binding.FROZEN, detail)
    return {"ticket": ticket, "files": files}


def verify(ctx: Context, ticket: str) -> dict[str, Any]:
    """Recompute hashes and compare with examples.lock. Raises no_lock when unfrozen."""
    base = ticket_dir(ctx, ticket)
    lock_file = base / LOCK_NAME
    if not lock_file.is_file():
        raise FactoryError("no_lock", f"ticket {ticket} has no {LOCK_NAME}; run factory freeze first")
    lock = read_json(lock_file)
    locked = lock.get("files") if isinstance(lock, dict) else None
    if not isinstance(locked, dict):
        raise FactoryError("corrupt_json", f"{lock_file} has no files map")
    actual = hash_examples(base)
    mismatches: list[dict[str, str]] = []
    for rel in sorted(set(locked) | set(actual)):
        if rel not in actual:
            mismatches.append({"path": rel, "reason": "missing"})
        elif rel not in locked:
            mismatches.append({"path": rel, "reason": "extra"})
        elif locked[rel] != actual[rel]:
            mismatches.append({"path": rel, "reason": "changed"})
    return {"ok": not mismatches, "mismatches": mismatches}


def frozen_ticket_for(ctx: Context, path: str | Path) -> str | None:
    """The ticket id when path is a ticket's examples/ (or inside it) or its examples.lock.

    Relative paths resolve against the project root. Symlinks and '..' are resolved first,
    so an indirect path to a frozen file still matches.
    """
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = ctx.project / candidate
    for root in roots(ctx):
        try:
            rel = candidate.resolve(strict=False).relative_to(root.resolve(strict=False))
        except ValueError:
            continue
        parts = rel.parts
        if len(parts) < 2 or not _valid_id(parts[0]):
            return None
        if parts[1] == EXAMPLES or (len(parts) == 2 and parts[1] == LOCK_NAME):
            return parts[0]
        return None
    return None


def _cmd_verify_lock(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return verify(ctx, args.ticket)


def _cmd_ticket_show(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return show(ctx, args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add verify-lock and ticket show; freeze_check.py adds freeze."""
    ticket_p = sub.add_parser("ticket", help="read a ticket's frontmatter")
    ticket_sub = ticket_p.add_subparsers(dest="ticket_command", required=True)
    show_p = ticket_sub.add_parser("show", help="print a ticket's kind, after and frozen state")
    show_p.add_argument("ticket")
    show_p.set_defaults(func=_cmd_ticket_show)
    verify_p = sub.add_parser("verify-lock", help="check a ticket's examples against examples.lock")
    verify_p.add_argument("ticket")
    verify_p.set_defaults(func=_cmd_verify_lock)
