"""Risk tier computed from the change, outside the agent's reach (ARCHITECTURE.md AD-10, R14).

`factory tier ID` diffs the working tree against the commit the run's own change
starts from (`git diff --numstat`, unmerged.own_start), adds untracked files that
git does not ignore, and classifies the change. The stored tier only ever rises (runs.save_tier).
`factory verify` reports the tier and uses it for the advisory reviewer; only a protected path parks.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from factory_cli import config, project, runs, status_line, unmerged
from factory_cli.common import LIVE, REPORTS, Context, FactoryError, from_project, run_git

# What the CLI writes itself is not part of the change. runs/ and queue/ hold records and locks: any other file there is somebody's.
_BOOKKEEPING = re.compile(rf"\.factory/(?!(?:runs|queue)/(?![^/]+\.(?:json|lock)\Z))(?:{'|'.join((*LIVE, *REPORTS))}).*\Z")
# Factory state that is committed (tickets, intent, the feature map, the record of set-up), and bytecode caches a project
# that does not ignore them leaves untracked. They still meet the protected-path check, but
# their lines do not count toward the size of the change (one r1 run read 1,263 lines of
# untracked __pycache__ for a 52-line change).
_UNCOUNTED = re.compile(r"\A\.factory/(?:(?:tickets|intent)/|(?:features|installed)\.json\Z)|(?:\A|/)__pycache__/|\.py[co]\Z")
# The tier settings live here, so the change must not be able to edit them unseen.
ALWAYS_PROTECTED = (".factory/overrides.toml", ".codex/**", ".agents/skills/**", ".cursor/**", ".grok/**")
PORTABLE_PROTECTED = (".factory/authority.toml", ".factory/installed.json")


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
    """The first protected pattern the path matches, or None. The change's commits hold the files beside the project's folder too:
    there a pattern counts from any folder, since .github/ lies at the top and another project has settings of its own."""
    parts = path.split("/")
    names = [path, *("/".join(parts[at:]) for at in range(1, len(parts)))] if parts[0] == ".." else [path]
    return next((pattern for pattern in patterns if any(map(glob_to_regex(pattern).match, names))), None)


def _tracked_changes(project: Path, base_sha: str, binary_lines: int) -> dict[str, int]:
    """Lines changed per tracked path, working tree against base_sha."""
    out = run_git(project, "diff", "--numstat", "--no-renames", "-z", base_sha, "--")
    records = [record.split("\t", 2) for record in out.split("\0") if record]
    lines = [binary_lines if "-" in (added, deleted) else int(added) + int(deleted) for added, deleted, _path in records]
    return dict(zip(from_project(project, (path for *_counts, path in records)), lines))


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
    out = run_git(project, "ls-files", "--others", "--exclude-standard", "-z")
    return {
        name: _file_lines(project / name, binary_lines)
        for name in out.split("\0") if name
    }


def changed_files(ctx: Context, base_sha: str, binary_lines: int) -> dict[str, int]:
    """Every changed path with its line count, what the kernel wrote left out."""
    changes = _tracked_changes(ctx.project, base_sha, binary_lines)
    changes.update(_untracked_changes(ctx.project, binary_lines))
    marked = status_line.marked(ctx.project, base_sha)
    return {path: lines for path, lines in changes.items() if path not in marked and not _BOOKKEEPING.match(path)}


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


def _inputs(ctx: Context, record: dict) -> tuple[dict, dict[str, int]]:
    """Use the same paths and policy for classification and plan approval."""
    settings = config.load(ctx)["tier"]
    if project.portable(ctx):
        settings = {**settings, "protected_paths": [*PORTABLE_PROTECTED, *settings.get("protected_paths", [])]}
    binary_lines = _limits(settings)[0] + 1
    changes = changed_files(ctx, unmerged.own_start(ctx, record), binary_lines)
    return changes, settings


def protected_changes(ctx: Context, record: dict) -> list[str]:
    changes, settings = _inputs(ctx, record)
    patterns = [*ALWAYS_PROTECTED, *settings.get("protected_paths", [])]
    return sorted(path for path in changes if protected_match(path, patterns) is not None)


def compute(ctx: Context, ticket: str) -> dict:
    """Compute the tier for a run and store the higher of stored and computed."""
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'; run `factory run create` first")
    changes, settings = _inputs(ctx, record)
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
