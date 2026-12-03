"""Frozen acceptance examples (SPINE AD-7): freeze, verify-lock, and the guard's path test.

A ticket lives at .factory/tickets/<id>/ with examples/ and, once frozen, examples.lock
shaped {"schema": 1, "files": {"<relpath>": "<sha256>"}}. Paths in the lock are relative
to the ticket directory, POSIX style, for example "examples/accept-basic.md".

ticket.md frontmatter may carry `kind: feature|bug|refactor|spike` (default feature) and
`after: [id, ...]`, the tickets whose runs must be done first (SPINE AD-5, AD-16).
"""

from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from typing import Any

from factory_cli import cases, config, runs
from factory_cli.context import parse_frontmatter
from factory_cli.common import Context, FactoryError, read_json, write_json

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


def ticket_dir(ctx: Context, ticket: str) -> Path:
    return tickets_root(ctx) / validate_id(ticket)


def lock_path(ctx: Context, ticket: str) -> Path:
    return ticket_dir(ctx, ticket) / LOCK_NAME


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


def _load_run(ctx: Context, ticket: str) -> dict[str, Any] | None:
    loader = getattr(runs, "load", None)
    if loader is not None:
        return loader(ctx, ticket)
    path = ctx.state / "runs" / f"{ticket}.json"
    return read_json(path) if path.is_file() else None


def _check_refreeze(ctx: Context, ticket: str) -> None:
    if not lock_path(ctx, ticket).exists():
        return
    record = _load_run(ctx, ticket)
    if record is None or record.get("phase") == "intake":
        return
    raise FactoryError(
        "already_frozen",
        f"ticket {ticket} is frozen and its run is in phase {record.get('phase')!r}; "
        "changing examples takes a new intent entry and a new intake",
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
    return {"ticket": ticket, **meta(ctx, ticket), "frozen": lock_path(ctx, ticket).is_file()}


def red_first(ctx: Context, ticket: str, kind: str) -> dict[str, Any]:
    """Run each pytest accept-* case against the tree as it is now, before the build.

    Every case must fail. A case that passes tests nothing new (not_red); one that cannot
    run is no check (case_error). Cases that are not pytest are listed as unchecked.
    Refactor tickets and red_first = false skip the check.
    """
    cfg = config.load(ctx)
    if not cfg.get("freeze", {}).get("red_first", True):
        return {"checked": [], "unchecked": [], "skipped": "freeze.red_first is false"}
    if kind == "refactor":
        return {"checked": [], "unchecked": [], "skipped": "refactor: the accept case runs tests that pass today"}
    timeout = int(cfg.get("gate", {}).get("timeout_seconds", 300))
    checked: list[dict[str, Any]] = []
    unchecked: list[str] = []
    for path in cases.case_files(ticket_dir(ctx, ticket) / EXAMPLES):
        if not path.name.startswith("accept-"):
            continue
        item = cases.run_case(ctx, path, timeout)
        if item["result"] == "unchecked":
            unchecked.append(item["check"])
        elif item["result"] == "pass":
            raise FactoryError(
                "not_red", f"ticket {ticket}: {item['check']} already passes before the build "
                f"({item['command']}); an accept case must fail until the change exists",
            )
        elif item["result"] == "error":
            raise FactoryError("case_error", f"ticket {ticket}: {item['check']} cannot run: {item['detail']}")
        else:
            checked.append({"case": item["check"], "exit_code": item["exit_code"]})
    return {"checked": checked, "unchecked": unchecked, "skipped": None}


def freeze(ctx: Context, ticket: str) -> dict[str, Any]:
    """Hash examples/ and write examples.lock. Refuses an invalid kind or after, and an
    accept case that already passes (red-first)."""
    base = ticket_dir(ctx, ticket)
    kind = meta(ctx, ticket)["kind"]
    if not (base / EXAMPLES).is_dir():
        raise FactoryError("not_found", f"ticket {ticket} has no {EXAMPLES}/ directory")
    files = hash_examples(base)
    _check_cases(ticket, files)
    _check_refreeze(ctx, ticket)
    red = red_first(ctx, ticket, kind)
    if hash_examples(base) != files:
        raise FactoryError("case_error", f"ticket {ticket}: running the accept cases changed files under "
                           f"{EXAMPLES}/; a case must not write there")
    write_json(base / LOCK_NAME, {"schema": LOCK_SCHEMA, "files": files})
    return {"ticket": ticket, "files": files, "red_first": red}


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
    root = tickets_root(ctx).resolve(strict=False)
    try:
        rel = candidate.resolve(strict=False).relative_to(root)
    except ValueError:
        return None
    parts = rel.parts
    if len(parts) < 2 or not _valid_id(parts[0]):
        return None
    if parts[1] == EXAMPLES or (len(parts) == 2 and parts[1] == LOCK_NAME):
        return parts[0]
    return None


def _cmd_freeze(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return freeze(ctx, args.ticket)


def _cmd_verify_lock(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return verify(ctx, args.ticket)


def _cmd_ticket_show(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return show(ctx, args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add freeze, verify-lock and ticket show."""
    ticket_p = sub.add_parser("ticket", help="read a ticket's frontmatter")
    ticket_sub = ticket_p.add_subparsers(dest="ticket_command", required=True)
    show_p = ticket_sub.add_parser("show", help="print a ticket's kind, after and frozen state")
    show_p.add_argument("ticket")
    show_p.set_defaults(func=_cmd_ticket_show)
    freeze_p = sub.add_parser("freeze", help="hash a ticket's examples into examples.lock")
    freeze_p.add_argument("ticket")
    freeze_p.set_defaults(func=_cmd_freeze)
    verify_p = sub.add_parser("verify-lock", help="check a ticket's examples against examples.lock")
    verify_p.add_argument("ticket")
    verify_p.set_defaults(func=_cmd_verify_lock)
