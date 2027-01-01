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
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from factory_cli import binding, claims, runs
from factory_cli.context import parse_frontmatter
from factory_cli.common import Context, FactoryError, atomic_write, is_text, read_json, shown, write_json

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


def _bytecode(path: Path) -> bool:
    return "__pycache__" in path.parts or path.suffix == ".pyc"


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
        if path.is_file() and not _bytecode(path)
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
    """Kind, prerequisites and optional high review from ticket.md frontmatter; defaults when the file or keys are absent."""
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
    result = {"kind": kind, "after": _parse_after(ticket, fields.get("after", ""))}
    if fields.get("review", "").strip().lower() == "high":
        result["review"] = "high"
    return result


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
    pending = _pending(runs.load(ctx, ticket) or {})
    if pending and (files != pending or (base / EXAMPLES).is_symlink()
                    or any(p.is_symlink() for p in (base / EXAMPLES).iterdir())):
        raise FactoryError("draft_changed", "Restore the original submitted files before freezing the draft.")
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


def _pending(record: dict) -> dict | None:
    """Only the first submission is bound here. After freeze the existing lock and undo rules own it."""
    for entry in reversed(record.get("history", [])):
        if entry["event"] in (binding.FROZEN, binding.UNFROZEN):
            break
        if entry["event"] == "drafted":
            return entry["detail"]["files"]
    return None


def require_no_draft(ctx: Context, ticket: str) -> None:
    """Unfrozen examples are inputs to freeze, never evidence for verify."""
    if lock_path(ctx, ticket).is_file():
        return
    folder = ticket_dir(ctx, ticket) / EXAMPLES
    if (_pending(runs.load(ctx, ticket) or {}) or folder.is_symlink()
            or any(is_example(path) and not _bytecode(path) for path in folder.rglob("*"))):
        raise FactoryError("unfrozen_examples", f"Inspect the draft for {ticket} and freeze it before verification. "
                           "No draft was run or credited.")


def _draft_input(ticket: str) -> dict[str, str]:
    """One complete set, read before taking the run lock. Nothing is executed."""
    def files(pairs):
        result = {}
        seen = set()
        for name, text in pairs:
            case = re.fullmatch(r"(accept|reject)-[A-Za-z0-9][A-Za-z0-9_.-]*\.[A-Za-z0-9]+", name)
            if ((name != NO_REJECT and not case) or len(name) > 180 or ".." in name
                    or name.casefold() in seen or name.endswith(".pyc")):
                raise FactoryError("invalid_draft", "Use distinct, flat accept-* and reject-* filenames or NO_REJECT.md.")
            if not isinstance(text, str) or not text.strip() or "\x00" in text or not is_text(text):
                raise FactoryError("invalid_draft", "Each draft file needs nonempty UTF-8 text.")
            seen.add(name.casefold())
            result[name] = text
        return result

    try:
        raw = b"" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.buffer.read(65537)
        if len(raw) > 65536:
            raise ValueError
        batch = json.loads(raw.decode("utf-8"), object_pairs_hook=files)
        if not isinstance(batch, dict):
            raise ValueError
    except (ValueError, RecursionError) as exc:
        raise FactoryError("invalid_draft", "Supply one JSON object of filenames to text on stdin, up to 64 KiB.") from exc
    _check_cases(ticket, batch)
    return batch


def _draft_target(ctx: Context, ticket: str) -> Path:
    folder = ticket_dir(ctx, ticket)
    target = folder / EXAMPLES
    paths = (ctx.state, ctx.state / "cache", runs.runs_dir(ctx), runs.record_path(ctx, ticket),
             runs.lock_path(ctx, ticket), claims.write_lock_path(runs.runs_dir(ctx), ticket),
             folder.parent, folder, folder / TICKET_FILE, folder / LOCK_NAME, target)
    if any(path.is_symlink() for path in paths):
        raise FactoryError("corrupt_state", "A draft needs ordinary ticket and run paths without symbolic links.")
    if not (folder / TICKET_FILE).is_file():
        raise FactoryError("ticket_missing", "Restore the original ticket before submitting a draft.")
    if target.exists() or (folder / LOCK_NAME).exists():
        raise FactoryError("existing_examples", "Preserve the existing examples. Inspect the draft or verify its lock.")
    return target


def _first_draft(run: dict) -> bool:
    """Allow scope clarification before the first plan request, never a return from build."""
    history = run.get("history", [])
    if (run.get("plan_request") or run.get("approved_plan")
            or any(e["event"] in (binding.FROZEN, binding.UNFROZEN, "verdict") for e in history)):
        return False
    moves = [(e["phase"], runs._detail(e)) for e in history if e["event"] == "advanced"]
    if run["phase"] == "build":
        return run.get("tier") != "high" and [(p, d.get("note")) for p, d in moves] == [
            ("plan", "lane fast"), ("build", "lane fast")]
    if run["phase"] != "plan" or not moves or moves[0][0] != "plan":
        return False
    # A full plan can raise its tier before the first approval request.
    lane = moves[0][1].get("note")
    if lane != "lane full" and not (lane == "lane high" and run.get("tier") == "high"):
        return False
    # Resuming clears the live request, so also check the history of the scope.
    return all(phase in ("plan", "parked", "ground")
               and not ("requested_plan" in detail or "approved_plan" in detail or "budget" in detail)
               and (phase != "ground" or detail.get("answer"))
               for phase, detail in moves)


FREEZE_PUBLISHED = "An ordinary freeze can still check the base, without an early snapshot."
RESTORE_DRAFT = "Restore the recorded draft with identical files on the clean starting checkout."
_NO_DRAFT = ("No draft was recorded. If examples are required, submit them on the clean starting checkout "
             "before proceeding. Otherwise, ")
CONTINUE_PLAN = _NO_DRAFT + "continue the plan with any required approval."
VERIFY_WITH_TESTS = (_NO_DRAFT + "if project tests cover the change, run factory verify with this ticket and session "
                     "when ready. Report the missing early snapshot.")


def draft_recovery(run: dict) -> str:
    """A refused draft has no examples directory to freeze."""
    if _pending(run) is not None:
        return RESTORE_DRAFT
    return VERIFY_WITH_TESTS if run["phase"] == "build" else CONTINUE_PLAN


def _cmd_draft(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import example_files, fair_base, freeze_check, unmerged, verify_examples

    ticket = validate_id(args.ticket)
    files = _draft_input(ticket)
    target = _draft_target(ctx, ticket)
    with runs._open_record(ctx, ticket) as run:
        runs._check_session(ctx, ticket, args.session, live=True)
        claim = claims.read_lock(runs.runs_dir(ctx), ticket)
        if not claim or claim.get("worktree") != str(ctx.project.resolve()) or run.get("ticket") != ticket:
            raise FactoryError("wrong_checkout", "Use the checkout holding this ticket's live claim.")
        require_lock(ctx, run)
        if not _first_draft(run):
            raise FactoryError("not_fresh", "Submit the first examples on a fresh fast build or an initial full or high "
                               "plan before requesting approval.")
        unmerged.require_ticket(ctx, ticket)
        # An interrupted write leaves at most a private cache directory, never half a ticket.
        cache = ctx.state / "cache"
        cache.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="draft-", dir=cache) as stage:
            for name, text in files.items():
                atomic_write(Path(stage) / name, text)
            if fair_base.pending(ctx) is not None:
                raise FactoryError("baseline_changed", "Resolve the interrupted base comparison before drafting.")
            freeze_check._baseline(ctx, ticket, drafting=True)
            _draft_target(ctx, ticket)
            runs._check_session(ctx, ticket, args.session, live=True)
            # Record the expected bytes before publishing. A lost reply or an interrupted
            # rename permits restoring the same set, never a different submission.
            hashes = {f"{EXAMPLES}/{name}": _sha256(Path(stage) / name) for name in files}
            pending = _pending(run)
            if pending is not None and pending != hashes:
                raise FactoryError("draft_changed", "Restore the same draft that this run already accepted.")
            if pending is None:
                # A recorded draft can only be restored byte for byte.
                for name in files:
                    path = Path(stage) / name
                    if name != NO_REJECT and verify_examples.example_command(ctx, path) is None:
                        raise FactoryError("invalid_draft", f"{name} needs a first line like '# run: <command>' "
                                           "in its comment style. Resubmit the complete set. No draft was recorded.")
                    place = example_files.place(path, NO_REJECT)
                    problem = place and example_files.bad_place(place, (ctx.project,))
                    if problem:
                        raise FactoryError("invalid_draft", f"{name}: {problem}. Choose an unused project path and "
                                           "resubmit the complete set. No draft was recorded.")
                runs._event(run, "drafted", {"files": hashes})
                runs._save(ctx, run)
            runs._check_session(ctx, ticket, args.session, live=True)
            os.rename(stage, target)
    return {"ticket": ticket, "files": sorted(files), "frozen": False}


def _cmd_verify_lock(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return verify(ctx, args.ticket)


def _cmd_ticket_show(args: argparse.Namespace, ctx: Context) -> dict[str, Any]:
    return show(ctx, args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add verify-lock and the ticket commands; freeze_check.py adds freeze."""
    ticket_p = sub.add_parser("ticket", help="inspect a ticket or submit its first examples")
    ticket_sub = ticket_p.add_subparsers(dest="ticket_command", required=True)
    show_p = ticket_sub.add_parser("show", help="print a ticket's kind, after and frozen state")
    show_p.add_argument("ticket")
    show_p.set_defaults(func=_cmd_ticket_show)
    draft = ticket_sub.add_parser(
        "draft", help="stage first examples on a fresh fast build or initial full or high plan "
                      "from a JSON filename-to-text map on stdin",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Stage the first examples in the clean checkout where you hold the claim.\n"
            "Use a fresh fast build or an initial full or high plan before asking for approval.\n\n"
            "Pipe one UTF-8 JSON object (up to 64 KiB) to stdin. Use distinct filenames\n"
            "with extensions and no directories. Each value is the nonempty text of a file.\n"
            "Include an accept-* file and either a reject-* file or NO_REJECT.md\n"
            "explaining why no rejection applies. Drafting does not run or freeze them."
        ),
        epilog="""Example input for a fixed greeting
{
  "accept-hello.sh": "test -f greeting.txt && grep -qx hello greeting.txt",
  "NO_REJECT.md": "The greeting takes no input."
}""",
    )
    draft.add_argument("ticket")
    draft.add_argument("--session", required=True)
    draft.set_defaults(func=_cmd_draft)
    verify_p = sub.add_parser("verify-lock", help="check a ticket's examples against examples.lock")
    verify_p.add_argument("ticket")
    verify_p.set_defaults(func=_cmd_verify_lock)
