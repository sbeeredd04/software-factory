"""A live, read-only join of Git's working files and the feature map. No test execution."""

from __future__ import annotations

import ast
import os
import stat
import subprocess
import warnings
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path, PurePosixPath

from factory_cli import feature_select, features
from factory_cli.common import Context, FactoryError

_SAMPLE = 20
_MAX_SOURCE = 2 * 1024 * 1024  # Limit AST work, never the physical line count.
_KINDS = ("text", "binary", "missing", "unreadable", "symlink", "submodule", "special")
_OWNERSHIP = ("unmapped", "mapped", "ambiguous")


def _listed(root: Path) -> dict[str, str]:
    """Keep deleted index entries and gitlinks. Separate queries avoid parsing an untracked name as index metadata."""
    def names(*options):
        try:
            proc = subprocess.run(["git", "--no-optional-locks", "-C", str(root), "ls-files", "-z", *options],
                                  capture_output=True)
        except OSError as exc:
            raise FactoryError("git_failed", "Cannot inspect Git files.") from exc
        if proc.returncode or proc.stderr:
            raise FactoryError("git_failed", "Incomplete Git inventory. Check the project root and file permissions.")
        return filter(None, os.fsdecode(proc.stdout).split("\0"))

    paths = {name.rstrip("/"): "untracked" for name in names("--others", "--exclude-standard")}
    for row in names("--stage"):
        metadata, name = row.split("\t", 1)
        paths[name] = "submodule" if metadata.startswith("160000 ") else "tracked"
    return paths


def _symbols(source: str) -> tuple[str, list[dict]]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # A parser warning can include the source line.
            tree = ast.parse(source)
        symbols = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                start = min([node.lineno] + [d.lineno for d in node.decorator_list])
                symbols.append({"name": node.name, "kind": type(node).__name__, "start": start, "end": node.end_lineno})
        return "parsed", sorted(symbols, key=lambda row: row["start"])
    except (SyntaxError, ValueError, RecursionError, OverflowError):
        return "syntax_error", []


def _read(root: Path, name: str, detail: bool, row: dict) -> str:
    """Open one component at a time. Even a tracked directory can have been replaced by a link."""
    with ExitStack() as stack:
        parent = None
        path = PurePosixPath(name)
        try:
            for component in (str(root), *path.parts[:-1]):
                parent = os.open(component, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=parent)
                stack.callback(os.close, parent)
            mode = os.stat(path.name, dir_fd=parent, follow_symlinks=False).st_mode
            if stat.S_ISLNK(mode):
                return "symlink"
            if not stat.S_ISREG(mode):
                return "special"
            fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            stream = stack.enter_context(os.fdopen(fd, encoding="utf-8-sig"))
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                return "special"
            parse = detail and path.suffix == ".py"
            body, lines, tail = [], 0, ""
            while chunk := stream.read(65536):
                if "\0" in chunk:
                    return "binary"
                lines += chunk.count("\n")
                tail = chunk[-1]
                if parse:
                    if stream.buffer.tell() > _MAX_SOURCE:
                        parse = False
                    else:
                        body.append(chunk)
            lines += int(tail not in ("", "\n"))
            row.update(lines=lines, range=[1, lines] if lines else [])
            if parse:
                row["symbol_status"], row["symbols"] = _symbols("".join(body))
            else:
                row["symbol_status"] = "too_large" if path.suffix == ".py" else "not_python"
            return "text"
        except FileNotFoundError:
            return "missing"
        except UnicodeDecodeError:
            return "binary"
        except OSError:
            return "unreadable"


def _requested(name: str) -> str:
    path = PurePosixPath(name)
    if not path.name or path.is_absolute() or ".." in path.parts or "\0" in name:
        raise FactoryError("invalid_path", "Use project-relative file paths without '..'.")
    return str(path)


def _graph(feats: dict, detail: bool) -> dict:
    """Count direct writer/reader/data triples. Several read patterns may match one write."""
    readers, writers = defaultdict(set), defaultdict(set)
    for fid, entry in feats.items():
        for key in entry.get("reads", ()):
            readers[key].add(fid)
        for key in entry.get("writes", ()):
            writers[key].add(fid)
    matches = feature_select._link_index(sorted(readers))
    missing = {fid for fid, e in feats.items() if not e.get("tests")}
    blocked = {fid for fid, e in feats.items() if e["status"] not in feature_select.RUN_STATUSES}
    skipped = missing | blocked
    result = {
        "evidence": "Declared data links only. Runnable endpoint checks do not establish that a link works.",
        "declared_links": 0, "self_links": 0, "both_runnable": 0, "missing_tests": 0, "nonrunnable_status": 0,
    }
    if detail:
        result["links"] = []
    for data, sources in sorted(writers.items()):
        targets = defaultdict(list)
        for name in matches(data):
            for reader in readers[name]:
                targets[reader].append(name)
        # Count even dense fan-in without materializing a cross product in the summary.
        total = len(sources) * len(targets)
        result["declared_links"] += total
        result["self_links"] += len(sources.intersection(targets))
        result["both_runnable"] += len(sources - skipped) * len(targets.keys() - skipped)
        result["missing_tests"] += total - len(sources - missing) * len(targets.keys() - missing)
        result["nonrunnable_status"] += total - len(sources - blocked) * len(targets.keys() - blocked)
        if detail:
            ordered = sorted(targets.items())
            for writer in sorted(sources):
                for reader, names in ordered:
                    ends = {writer, reader}
                    result["links"].append({
                        "writer": writer, "reader": reader, "data": data, "reads": names,
                        "missing_tests": sorted(ends & missing),
                        "nonrunnable_status": {fid: feats[fid]["status"] for fid in sorted(ends & blocked)},
                    })
    from factory_cli import feature_link

    declarations = feature_link.declarations(feats)
    checked = {(r["writer"], r["reader"], r["data"]) for r in declarations if r["valid"]}
    result["assigned_checks"] = len(checked)
    result["unassigned"] = result["declared_links"] - len(checked)
    result["stale_checks"] = len(declarations) - len(checked)
    if detail and declarations:
        result["stale"] = [{k: row[k] for k in ("writer", "reader", "data")} for row in declarations if not row["valid"]]
        for link in result["links"]:
            if (link["writer"], link["reader"], link["data"]) in checked:
                link["check_assigned"] = True
    return result


def inventory(ctx: Context, files: list[str] | None = None, *, all_files: bool = False) -> dict:
    """One vote per feature per file. Multiple matches share one ambiguous line count."""
    requested = {_requested(name) for name in files or ()}
    if ctx.state.is_symlink() or features.map_path(ctx).is_symlink():
        raise FactoryError("invalid_path", "Cannot inventory a linked feature map.")
    feats = features.load(ctx) or {}
    declarations = defaultdict(set)
    pending = set()
    for fid, entry in feats.items():
        for pattern in entry.get("files", []):
            # Git lists canonical paths. Directory spellings retain their final slash.
            declarations[feature_select._file_spellings(pattern)[2]].add((fid, pattern))
            pending.add((fid, pattern))
    candidates = feature_select._link_index(sorted(declarations))
    paths = _listed(ctx.project)
    counts = Counter(features=len(feats), files=len(paths), lines=0)
    counts.update(dict.fromkeys(_KINDS + _OWNERSHIP, 0))
    counts.update({key + "_lines": 0 for key in _OWNERSHIP})
    gaps, details = defaultdict(list), {}
    for name, source in sorted(paths.items()):
        row = {"source": source, "lines": None, "range": [], "symbols": [], "symbol_status": "unavailable"}
        detail = all_files or name in requested
        kind = "submodule" if source == "submodule" else _read(ctx.project, name, detail, row)
        matches = {owner for key in candidates(name) if feature_select.matches(name, key) for owner in declarations[key]}
        if kind != "missing":
            pending.difference_update(matches)
        owners = sorted({fid for fid, _ in matches})
        ownership = _OWNERSHIP[min(2, len(owners))]
        counts[kind] += 1
        counts[ownership] += 1
        counts["lines"] += row["lines"] or 0
        counts[ownership + "_lines"] += row["lines"] or 0
        for key in (kind, ownership):
            if key not in ("text", "mapped") and len(gaps[key]) < _SAMPLE:
                gaps[key].append(name)
        if detail:
            details[name] = {**row, "kind": kind, "owners": owners}
    for name in sorted(requested - paths.keys()):
        details[name] = {"kind": "unlisted", "owners": [], "lines": None, "range": [], "symbols": [],
                         "symbol_status": "unavailable"}
    stale = defaultdict(list)
    for fid, pattern in sorted(pending):
        stale[fid].append(pattern)
    return {
        "scope": "Tracked and nonignored untracked files in this checkout. UTF-8 text lines counted once.",
        "evidence": "Declared file ownership only. No assertions, executed lines or branch coverage measured.",
        "counts": dict(counts), "gaps": dict(gaps), "sample_limit": _SAMPLE, "stale": dict(stale),
        "coverage_gaps": feature_select.coverage_gaps(feats, feats), "graph": _graph(feats, all_files), "files": details,
    }
