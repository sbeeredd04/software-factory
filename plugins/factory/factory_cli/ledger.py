"""`factory ledger-check`: shipped tickets and the intent log are append-only (A3).

A first slice of D1's C1 check. A ticket is shipped on base when the base tree holds its
run record in phase done and its examples.lock. In the working tree that run record must
still be done, and the lock and every example file must be byte-equal to base, with none
added or removed. The intent log must begin with the base log's bytes.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

from factory_cli import runs, tickets
from factory_cli.common import STATE_DIR, Context, dumps

RUNS = f"{STATE_DIR}/{runs.RUNS_DIR}/"
TICKETS = f"{STATE_DIR}/tickets/"
INTENT_LOG = f"{STATE_DIR}/intent/log.jsonl"
SHIPPED_PHASE = "done"


def _git(ctx: Context, *args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=ctx.project, capture_output=True, check=False)


def _usage(message: str) -> None:
    sys.stdout.write(dumps({"error": {"code": "usage", "message": message}}))
    raise SystemExit(2)


def resolve(ctx: Context, ref: str) -> str:
    """The commit a base ref names; a ref that does not resolve is a usage error."""
    if not ref or ref.startswith("-"):
        _usage(f"base ref {ref!r} is not a ref")
    out = _git(ctx, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
    if out.returncode != 0 or not out.stdout.strip():
        _usage(f"base ref {ref!r} does not resolve to a commit")
    return out.stdout.decode().strip()


def _base_paths(ctx: Context, sha: str) -> set[str]:
    out = _git(ctx, "ls-tree", "-r", "-z", "--name-only", sha, "--", STATE_DIR)
    return {name for name in out.stdout.decode().split("\0") if name}


def _base_blob(ctx: Context, sha: str, path: str) -> bytes:
    return _git(ctx, "show", f"{sha}:{path}").stdout


def _phase(raw: bytes | None) -> str | None:
    try:
        record = json.loads(raw) if raw is not None else None
    except ValueError:
        return None
    return record.get("phase") if isinstance(record, dict) else None


def shipped(ctx: Context, sha: str, paths: set[str]) -> list[str]:
    """Ticket ids shipped on base, sorted."""
    found = []
    for path in sorted(paths):
        if not (path.startswith(RUNS) and path.endswith(".json")) or "/" in path[len(RUNS):]:
            continue
        ticket = path[len(RUNS):-len(".json")]
        lock = f"{TICKETS}{ticket}/{tickets.LOCK_NAME}"
        if lock in paths and _phase(_base_blob(ctx, sha, path)) == SHIPPED_PHASE:
            found.append(ticket)
    return found


def _read(ctx: Context, path: str) -> bytes | None:
    target = ctx.project / path
    return target.read_bytes() if target.is_file() else None


def _frozen_paths(ticket: str, paths: set[str]) -> set[str]:
    folder = f"{TICKETS}{ticket}/"
    examples = f"{folder}{tickets.EXAMPLES}/"
    return {p for p in paths if p == f"{folder}{tickets.LOCK_NAME}" or p.startswith(examples)}


def _head_examples(ctx: Context, ticket: str) -> set[str]:
    folder = ctx.project / TICKETS / ticket / tickets.EXAMPLES
    if not folder.is_dir():
        return set()
    return {p.relative_to(ctx.project).as_posix() for p in folder.rglob("*") if p.is_file()}


def _ticket_problems(ctx: Context, sha: str, ticket: str, paths: set[str]) -> list[dict]:
    problems = []
    record = f"{RUNS}{ticket}.json"
    head_record = _read(ctx, record)
    if head_record is None:
        problems.append({"ticket": ticket, "path": record, "reason": "run record of a shipped ticket deleted"})
    elif _phase(head_record) != SHIPPED_PHASE:
        problems.append({"ticket": ticket, "path": record,
                         "reason": f"shipped ticket moved out of {SHIPPED_PHASE} (phase {_phase(head_record)})"})
    frozen = _frozen_paths(ticket, paths)
    for path in sorted(frozen):
        head = _read(ctx, path)
        if head is None:
            problems.append({"ticket": ticket, "path": path, "reason": "frozen file of a shipped ticket deleted"})
        elif head != _base_blob(ctx, sha, path):
            problems.append({"ticket": ticket, "path": path, "reason": "frozen file of a shipped ticket changed"})
    for path in sorted(_head_examples(ctx, ticket) - frozen):
        problems.append({"ticket": ticket, "path": path, "reason": "example added to a shipped ticket"})
    return problems


def _log_problems(ctx: Context, sha: str, paths: set[str]) -> list[dict]:
    if INTENT_LOG not in paths:
        return []
    base = _base_blob(ctx, sha, INTENT_LOG)
    head = _read(ctx, INTENT_LOG)
    if head is None:
        return [{"ticket": None, "path": INTENT_LOG, "reason": "intent log deleted"}] if base else []
    if not head.startswith(base):
        return [{"ticket": None, "path": INTENT_LOG, "reason": "intent log rewritten or truncated; it is append-only"}]
    return []


def check(ctx: Context, ref: str) -> dict:
    sha = resolve(ctx, ref)
    paths = _base_paths(ctx, sha)
    ids = shipped(ctx, sha, paths)
    problems = [p for ticket in ids for p in _ticket_problems(ctx, sha, ticket, paths)]
    problems.extend(_log_problems(ctx, sha, paths))
    return {"ok": not problems, "base": sha, "shipped": ids, "problems": problems}


def _handle(args: argparse.Namespace, ctx: Context) -> dict | None:
    result = check(ctx, args.base)
    if result["ok"]:
        return result
    sys.stdout.write(dumps(result))
    raise SystemExit(1)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `ledger-check --base REF`."""
    parser = sub.add_parser("ledger-check", help="refuse changes to shipped tickets or the intent log (A3)")
    parser.add_argument("--base", required=True, help="the base commit or ref to compare against")
    parser.set_defaults(func=_handle)
