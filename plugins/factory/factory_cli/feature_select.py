"""Feature-map selection: which features a change touches, their tests in verify, and the
parallel-safety query. The rule is docs/ARCHITECTURE.md AD-17.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict, deque
from collections.abc import Callable, Iterator
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from factory_cli import features
from factory_cli.common import Context

PREFIX = "feature "
RUN_STATUSES = ("verified", "shipped", "regressed")


def matches(path: str, pattern: str) -> bool:
    """path is pattern, lies under it as a directory, or matches it as an fnmatch glob."""
    pattern = pattern.strip()
    if not pattern:
        return False
    if path == pattern or path.startswith(pattern.rstrip("/") + "/"):
        return True
    return any(ch in pattern for ch in "*?[") and fnmatchcase(path, pattern)


def overlaps(a: str, b: str) -> bool:
    """Two file or data entries may name a common thing (approximate for glob against glob)."""
    return matches(a, b) or matches(b, a)


def changed_files(project: Path, base: str) -> list[str]:
    """Files that differ between base and the working tree, plus untracked; .factory/ excluded."""
    from factory_cli import fair_base

    return fair_base.changed_paths(project, base)


def _link_index(names: list[str]) -> Callable[[str], list[str]]:
    """Find overlaps for a member of the sorted names. Keep the original ordering."""
    patterns = set()
    parents = defaultdict(list)
    for name in names:
        # matches strips the pattern but not the path. Leave unusual spellings to it.
        if not name or name != name.strip() or any(c in name for c in "*?["):
            patterns.add(name)
        else:
            parents[name.rstrip("/")].append(name)

    def links(name: str) -> list[str]:
        if name in patterns:
            return [other for other in names if overlaps(name, other)]
        found = {name}
        found.update(p for p in patterns if overlaps(name, p))
        # Only slash boundaries can end an ancestor. Preserve internal repeated slashes.
        for i, char in enumerate(name):
            if char == "/":
                found.update(parents.get(name[:i], ()))
        # All descendants are contiguous, even for a directory ending in several slashes.
        prefix = name.rstrip("/") + "/"
        index = bisect_left(names, prefix)
        while index < len(names) and names[index].startswith(prefix):
            found.add(names[index])
            index += 1
        return sorted(found)

    return links


def _impact(feats: dict[str, dict], changed: list[str]) -> tuple[dict, set[str], set[str], dict]:
    """Keep one shortest explanation per feature. Only readers carry an effect onward."""
    touched, paths, reasons = {}, {}, {}
    unmatched = set(changed)
    readers, writers = defaultdict(set), defaultdict(set)
    files = sorted(unmatched)
    for fid, entry in sorted(feats.items()):
        for path in files:
            if any(matches(path, p) for p in entry["files"]):
                touched.setdefault(fid, path)
                unmatched.discard(path)
        for key in entry["reads"]:
            readers[key].add(fid)
        for key in entry["writes"]:
            writers[key].add(fid)

    names = sorted(readers.keys() | writers.keys())
    for name in names:
        for path in files:
            if matches(path, name):
                paths.setdefault(name, path)
                unmatched.discard(path)
    # A data file can itself be the starting point, with no mapped producer.
    origins = dict.fromkeys(paths)
    for fid, path in touched.items():
        reasons[fid] = {"kind": "file", "path": path}
        for name in feats[fid]["writes"]:
            origins.setdefault(name, fid)

    seeds = set(origins)
    pending = deque(sorted(seeds))
    co_writers = {}
    links = _link_index(names)
    while pending:
        name = pending.popleft()
        source = {"path": paths[name]} if name in paths else {"via": origins[name]}
        for link in links(name):
            edge = {"data": name, **source}
            if name != link:
                edge["matched"] = link
            if name in seeds:
                for fid in writers.get(link, ()):
                    co_writers.setdefault(fid, {"kind": "co_write", **edge})
            for fid in sorted(readers.get(link, ())):
                if fid in reasons:
                    continue
                reasons[fid] = {"kind": "read", **edge}
                # Even an untested or in-progress reader can feed a shipped feature.
                for output in sorted(feats[fid]["writes"]):
                    if output not in origins:
                        origins[output] = fid
                        pending.append(output)
    # Keep the existing direct writer checks without inventing reverse data flow.
    for fid, reason in co_writers.items():
        reasons.setdefault(fid, reason)
    return touched, seeds, unmatched, reasons


def select(feats: dict[str, dict[str, Any]], changed: list[str]) -> dict[str, Any]:
    """Return the original seeds, downstream features and separate run/skip lists."""
    touched, data, unmatched, reasons = _impact(feats, changed)
    run, skipped = [], []
    for fid in sorted(reasons):
        entry = feats[fid]
        if entry["status"] in RUN_STATUSES and entry["tests"]:
            run.append(fid)
        else:
            skipped.append({"feature": fid, "status": entry["status"], "tests": len(entry["tests"])})
    return {"touched": sorted(touched), "data": sorted(data), "selected": run, "skipped": skipped,
            "reasons": reasons, "unmatched": sorted(unmatched),
            "tests": [{"feature": f, "command": cmd} for f in run for cmd in feats[f]["tests"]]}


def affected_command(ctx: Context, base: str | None, files: list[str] | None) -> dict[str, Any]:
    feats = features.load(ctx) or {}
    changed = sorted({f.strip() for f in files if f.strip()}) if files else changed_files(ctx.project, base or "HEAD")
    return {"changed": changed, **select(feats, changed)}


def verify_evidence(ctx: Context, base: Any, timeout: int, chosen: dict | None = None) -> list[dict]:
    """One item per selected test command. A red command runs again on the fair base with the
    base's own tests (verify_run._Base): red there too is inconclusive, otherwise fail. No map:
    no items, so verify is unchanged."""
    from factory_cli.verify_shell import item, run_shell

    if chosen is None:
        feats = features.load(ctx)
        if not feats:
            return []
        chosen = select(feats, changed_files(ctx.project, base.sha))
    evidence = []
    for skip in chosen["skipped"]:
        why = f"status {skip['status']}" if skip["tests"] else "no tests in the map"
        evidence.append(item(f"{PREFIX}{skip['feature']}", "", "skipped", f"selected, not run: {why}"))
    for test in chosen["tests"]:
        check, command = f"{PREFIX}{test['feature']}", test["command"]
        head = run_shell(command, ctx.project, timeout)
        if head["result"] != "fail":
            evidence.append(item(check, command, head["result"], head["detail"]))
            continue
        before = base.run(command, timeout, keep_tests=False)
        evidence.append(item(check, command, *judge_rerun(head, before)))
    return evidence


def judge_rerun(head: dict, before: dict) -> tuple[str, str]:
    """(result, detail) for a command red on the change, from its run on the base."""
    if before["result"] == "fail":
        return "inconclusive", (f"fails on the base too (base exit {before['code']}, change exit {head['code']}):"
                                f" {head['detail']}")
    state = "passes on the base" if before["result"] == "pass" else f"base run did not finish ({before['detail']})"
    return "fail", f"{state}, fails on the change: {head['detail']}"


def _conflict_rows(entries: list[dict], *, files: bool) -> Iterator[dict[int, set[str]]]:
    """For each feature, report overlaps with later owners in the same namespace."""
    owners = defaultdict(list)
    declarations = []
    for i, entry in enumerate(entries):
        # As in pairwise comparison, leave the last entry's fields unread if it has no peers.
        if i == len(entries) - 1 and not owners:
            declarations.append([])
            break
        names = entry["files"] if files else entry["reads"] + entry["writes"]
        declarations.append(names)
        for name in names:
            owners[name].append(i)
    links = _link_index(sorted(owners))
    for i, names in enumerate(declarations):
        row = defaultdict(set)
        for name in names:
            for other in links(name):
                for j in owners[other]:
                    if j > i:
                        row[j].add(name)
                        # File conflicts list both declarations. Data lists only the first.
                        if files:
                            row[j].add(other)
        yield row


def parallel(feats: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Pending features that share no file or data name with in-progress work or each other."""
    pending = sorted(f for f, e in feats.items() if e["status"] == "pending")
    busy = sorted(f for f, e in feats.items() if e["status"] == "in_progress")
    pool = busy + pending
    entries = [feats[f] for f in pool]
    files = _conflict_rows(entries, files=True)
    data = _conflict_rows(entries, files=False)
    conflicts, free, group = [], [], []
    blocked_by_busy, blocked_by_group = set(), set()
    for i, (paths, names) in enumerate(zip(files, data, strict=True)):
        later = paths.keys() | names.keys()
        for j in sorted(later):
            conflicts.append({"a": pool[i], "b": pool[j],
                              "files": sorted(paths.get(j, ())), "data": sorted(names.get(j, ()))})
        # All busy features and earlier group choices precede a pending candidate in pool order.
        if i < len(busy):
            blocked_by_busy.update(later)
        elif i not in blocked_by_busy:
            free.append(pool[i])
            if i not in blocked_by_group:
                group.append(pool[i])
                blocked_by_group.update(later)
    unmapped = [f for f in pending if not (feats[f]["files"] or feats[f]["reads"] or feats[f]["writes"])]
    return {"pending": pending, "busy": busy, "conflicts": conflicts, "free": free,
            "group": group, "unmapped": unmapped}
