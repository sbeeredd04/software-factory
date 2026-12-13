"""Risk tier computed from the change, outside the agent's reach (ARCHITECTURE.md AD-10, R14).

`factory tier ID` diffs the working tree against the run's base_sha
(`git diff --numstat`), adds untracked files that git does not ignore, and
classifies the change. The stored tier only ever rises (runs.save_tier).
`factory verify` reports the tier and uses it for the advisory reviewer; only a protected path parks.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

from factory_cli import config, runs
from factory_cli.common import Context, FactoryError

# Kernel bookkeeping the CLI writes itself; it is not part of the change.
_BOOKKEEPING = re.compile(r"\.factory/(?:runs/[^/]+\.(?:json|lock)|profile/.*|audit/.*)\Z")
# Factory state the loop writes on purpose (tickets, intent), and bytecode caches a project
# that does not ignore them leaves untracked. They still meet the protected-path check, but
# their lines do not count toward the size of the change (one r1 run read 1,263 lines of
# untracked __pycache__ for a 52-line change).
_UNCOUNTED = re.compile(r"\A\.factory/(?:tickets|intent)/|(?:\A|/)__pycache__/|\.py[co]\Z")
# The tier settings live here, so the change must not be able to edit them unseen.
ALWAYS_PROTECTED = (".factory/overrides.toml",)
_SHA = re.compile(r"[0-9a-fA-F]{4,64}\Z")


def glob_to_regex(pattern: str) -> re.Pattern[str]:
    """Compile a path glob: `**` spans directories, `*` and `?` stay inside one."""
    out: list[str] = []
    i = 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif pattern[i] == "*":
            out.append("[^/]*")
            i += 1
        elif pattern[i] == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(pattern[i]))
            i += 1
    return re.compile("".join(out) + r"\Z")


def protected_match(path: str, patterns: list[str]) -> str | None:
    """The first protected pattern the path matches, or None."""
    for pattern in patterns:
        if glob_to_regex(pattern).match(path):
            return pattern
    return None


def _git(project: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", *args], cwd=project, capture_output=True, text=True, errors="surrogateescape", check=True,
        )
    except FileNotFoundError as exc:
        raise FactoryError("git_failed", "git is not installed or not on PATH") from exc
    except subprocess.CalledProcessError as exc:
        detail = (exc.stderr or "").strip()
        raise FactoryError("git_failed", f"git {' '.join(args)} failed: {detail}") from exc
    return proc.stdout


def _tracked_changes(project: Path, base_sha: str, binary_lines: int) -> dict[str, int]:
    """Lines changed per tracked path, working tree against base_sha."""
    out = _git(project, "diff", "--numstat", "--no-renames", "-z", base_sha, "--")
    changes: dict[str, int] = {}
    for record in out.split("\0"):
        if not record:
            continue
        added, deleted, path = record.split("\t", 2)
        if added == "-" or deleted == "-":
            changes[path] = binary_lines
        else:
            changes[path] = int(added) + int(deleted)
    return changes


def _file_lines(path: Path, binary_lines: int) -> int:
    try:
        data = path.read_bytes()
    except OSError:
        return 0
    if b"\0" in data:
        return binary_lines
    lines = data.count(b"\n")
    return lines + 1 if data and not data.endswith(b"\n") else lines


def _untracked_changes(project: Path, binary_lines: int) -> dict[str, int]:
    """Lines per untracked, non-ignored file; every line counts as added."""
    out = _git(project, "ls-files", "--others", "--exclude-standard", "-z")
    return {
        name: _file_lines(project / name, binary_lines)
        for name in out.split("\0") if name
    }


def changed_files(ctx: Context, base_sha: str, binary_lines: int) -> dict[str, int]:
    """Every changed path with its line count, kernel bookkeeping left out."""
    changes = _tracked_changes(ctx.project, base_sha, binary_lines)
    changes.update(_untracked_changes(ctx.project, binary_lines))
    return {
        path: lines for path, lines in changes.items()
        if not _BOOKKEEPING.match(path)
    }


def _limits(settings: dict) -> tuple[int, int]:
    try:
        return int(settings["medium_lines"]), int(settings["high_lines"])
    except (KeyError, TypeError, ValueError) as exc:
        raise FactoryError("corrupt_config", f"tier.medium_lines and tier.high_lines must be integers: {exc}") from exc


def classify(changes: dict[str, int], settings: dict) -> tuple[str, list[str]]:
    """Return (tier, reasons) for the changed files under the tier settings."""
    medium, high = _limits(settings)
    patterns = [*ALWAYS_PROTECTED, *settings.get("protected_paths", [])]
    reasons: list[str] = []
    for path in sorted(changes):
        pattern = protected_match(path, patterns)
        if pattern is not None:
            reasons.append(f"protected path {path} matches {pattern}")
    protected = bool(reasons)
    counted = {path: lines for path, lines in changes.items() if not _UNCOUNTED.search(path)}
    total = sum(counted.values())
    summary = f"{total} lines changed in {len(counted)} files"
    if total > high:
        reasons.append(f"{summary}, more than tier.high_lines {high}")
    elif total > medium:
        reasons.append(f"{summary}, more than tier.medium_lines {medium}")
    else:
        reasons.append(f"{summary}, at most tier.medium_lines {medium}")
    if protected or total > high:
        return "high", reasons
    return ("medium" if total > medium else "low"), reasons


def compute(ctx: Context, ticket: str) -> dict:
    """Compute the tier for a run and store the higher of stored and computed."""
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'; run `factory run create` first")
    base_sha = record.get("base_sha")
    if not isinstance(base_sha, str) or not _SHA.match(base_sha):
        raise FactoryError("invalid_base", f"run '{ticket}' has no valid hex base_sha; recreate the run with --base-sha")
    settings = config.load(ctx)["tier"]
    binary_lines = _limits(settings)[0] + 1
    changes = changed_files(ctx, base_sha, binary_lines)
    computed, reasons = classify(changes, settings)
    saved = runs.save_tier(ctx, ticket, computed, reasons)
    if saved["tier"] != computed:
        reasons = [*reasons, f"stored tier {saved['tier']} is kept; a tier never lowers"]
    return {"tier": saved["tier"], "computed": computed, "reasons": reasons}


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    runs.record_path(ctx, args.ticket)  # validates the ticket id
    return compute(ctx, args.ticket)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `tier ID`."""
    parser = sub.add_parser("tier", help="compute the risk tier and store the higher one")
    parser.add_argument("ticket", help="ticket id")
    parser.set_defaults(func=_handle)
