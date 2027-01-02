"""Feature-map selection: which features a change touches, their tests in verify, and the
parallel-safety query. The rule is docs/ARCHITECTURE.md AD-17.
"""

from __future__ import annotations

import json
from bisect import bisect_left
from collections import defaultdict, deque
from collections.abc import Callable, Iterable, Iterator
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Any

from factory_cli import features, tally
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


def _file_key(path: str) -> str:
    """Match Git's project-relative spelling without rewriting data names or resolving paths."""
    start = 0
    while path.startswith("./", start):
        start += 2
    if start and start < len(path) and path[start] != "/" and not path[start].isspace():
        return path[start:]
    return path


def _file_spellings(path: str) -> tuple[str, str, str]:
    """Keep raw and prefix-only matches before comparing normalized literal paths."""
    short = _file_key(path)
    if ("//" in short or "/./" in short) and not any(c in short for c in "*?["):
        key = PurePosixPath(short)
        if key.parts and not key.is_absolute() and ".." not in key.parts and not key.parts[0][0].isspace():
            suffix = "/" if short.endswith(("/", "/.")) else ""
            return path, short, str(key) + suffix
    return path, short, short


def _pattern_prefix(name: str) -> str | None:
    """None for ordinary paths. For globs and padded input return the mandatory prefix."""
    if name and name == name.strip() and not any(c in name for c in "*?["):
        return None
    text = name.strip().rstrip("/")
    end = next((i for i, c in enumerate(text) if c in "*?["), len(text))
    return text[:end]


def _link_index(names: list[str]) -> Callable[[str], list[str]]:
    """Return overlapping members of the sorted names, including for queries outside the index."""
    parents = defaultdict(list)
    patterns = defaultdict(list)
    prefixes = {name: _pattern_prefix(name) for name in names}
    for name, prefix in prefixes.items():
        if prefix is None:
            parents[name.rstrip("/")].append(name)
        else:
            patterns[prefix].append(name)
    lengths = {len(prefix) for prefix in patterns}

    def links(name: str) -> list[str]:
        # First treat the raw name as a path. Only patterns whose prefix fits can accept it.
        found = set()
        for size in lengths:
            if size <= len(name):
                found.update(p for p in patterns.get(name[:size], ()) if matches(name, p))
        # Only slash boundaries can end an ancestor. Preserve internal repeated slashes.
        for i, char in enumerate(name):
            if char == "/":
                found.update(parents.get(name[:i], ()))
        # Now treat name as the pattern. Its candidate paths are contiguous in sorted order.
        prefix = prefixes[name] if name in prefixes else _pattern_prefix(name)
        pattern = prefix is not None
        if prefix is None:
            if name in prefixes:
                found.add(name)
            prefix = name.rstrip("/") + "/"
        index = bisect_left(names, prefix)
        while index < len(names) and names[index].startswith(prefix):
            if not pattern or matches(names[index], name):
                found.add(names[index])
            index += 1
        return sorted(found)

    return links


def _path_index(paths: Iterable[str]) -> Callable[[Iterable[str], bool], list[str]]:
    """Look up changed paths by mandatory prefix. Compare like spellings, keeping raw paths for reasons."""
    files = [_file_spellings(path) for path in paths]
    columns = [sorted((row[i], row[0]) for row in files) for i in range(3)]

    def matching(patterns: Iterable[str], data: bool = False) -> list[str]:
        found = set()
        for pattern in patterns:
            spellings = (pattern,) if data else _file_spellings(pattern)
            for column, name in zip(columns, spellings):
                prefix = _pattern_prefix(name)
                if prefix is None:
                    prefix = name.rstrip("/")
                index = bisect_left(column, (prefix,))
                while index < len(column) and column[index][0].startswith(prefix):
                    key, path = column[index]
                    if matches(key, name):
                        found.add(path)
                    index += 1
        return sorted(found)

    return matching


def _features_at(root: Path, base: str) -> dict:
    """Only current commands can run. Keep the base document local to this comparison."""
    from factory_cli import fair_base

    row = fair_base._git(root, "ls-tree", "-z", "--end-of-options", base, "--", f".factory/{features.MAP_NAME}")
    if not row.startswith(("100644 blob ", "100755 blob ")):
        return {}
    raw = fair_base._git(root, "cat-file", "blob", row.split()[2], binary=True)
    try:
        doc = json.loads(raw)
    except (ValueError, RecursionError):
        return {}
    if not isinstance(doc, dict) or doc.get("schema") != features.SCHEMA or not isinstance(doc.get("features"), dict):
        return {}
    return doc["features"]


def _prior_owners(root: Path, base: str, feats: dict, paths: list[str], declared: dict) -> dict:
    """Use only lost file declarations for surviving IDs."""
    from factory_cli import fair_base

    matching = _path_index(paths)
    prior = {}
    existing = None
    for fid, entry in feats.items():
        names = declared.get(fid, ())
        lost = set(names).difference(entry.get("files", ()))
        if not lost:
            continue
        for path in matching(lost, False):
            if existing is None:
                # A retired glob cannot own a file first introduced by this change.
                existing = set(fair_base._git(root, "ls-tree", "-rz", "--name-only", "--end-of-options", base).split("\0"))
            if path in existing:
                prior[fid] = {"kind": "base_file", "path": path}
                break
    return prior


def _impact(feats: dict[str, dict], changed: list[str], prior: dict[str, dict] | None = None) -> tuple[dict, set[str], set[str], dict]:
    """Keep one shortest explanation per feature. Only readers carry an effect onward."""
    touched, paths, reasons = {}, {}, {}
    unmatched = set(changed)
    readers, writers = defaultdict(set), defaultdict(set)
    matching = _path_index(unmatched)
    for fid, entry in sorted(feats.items()):
        for path in matching(entry.get("files", ()), False):
            touched.setdefault(fid, path)
            unmatched.discard(path)
        if prior and fid in prior and fid not in touched:
            touched[fid] = prior[fid]["path"]
            reasons[fid] = prior[fid]
        for key in entry["reads"]:
            readers[key].add(fid)
        for key in entry["writes"]:
            writers[key].add(fid)

    names = sorted(readers.keys() | writers.keys())
    for name in names:
        for path in matching((name,), True):
            paths.setdefault(name, path)
            unmatched.discard(path)
    # A data file can itself be the starting point, with no mapped producer.
    origins = dict.fromkeys(paths)
    for fid, path in touched.items():
        reasons.setdefault(fid, {"kind": "file", "path": path})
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


def select(feats: dict[str, dict[str, Any]], changed: list[str], *, prior: dict[str, dict] | None = None) -> dict[str, Any]:
    """Return the original seeds, downstream features and separate run/skip lists."""
    touched, data, unmatched, reasons = _impact(feats, changed, prior)
    run, skipped = [], []
    for fid in sorted(reasons):
        entry = feats[fid]
        if entry["status"] in RUN_STATUSES and entry["tests"]:
            run.append(fid)
        else:
            skipped.append({"feature": fid, "status": entry["status"], "tests": len(entry["tests"])})
    result = {"touched": sorted(touched), "data": sorted(data), "selected": run, "skipped": skipped,
              "reasons": reasons, "unmatched": sorted(unmatched),
              "tests": [{"feature": f, "command": cmd} for f in run for cmd in feats[f]["tests"]]}
    if any(feats[fid].get("link_checks") for fid in reasons):
        from factory_cli import feature_link

        links = []
        for row in feature_link.declarations(feats):
            if row["reader"] in reasons:
                names = sorted(s for s in feats[row["reader"]]["reads"] if overlaps(row["data"], s))
                links.append({**row, "reads": names})
        if links:
            result["link_checks"] = links
    return result


def coverage_gaps(feats: dict[str, dict], scope: Iterable[str]) -> dict[str, Any]:
    """Advisory gaps only. A reader can depend on data supplied outside this map."""
    ids = sorted(scope)
    writers = {name for entry in feats.values() for name in entry.get("writes", ())}
    reads = {name for fid in ids for name in feats[fid].get("reads", ())}
    unresolved = reads - writers
    if unresolved and writers:
        links = _link_index(sorted(writers))
        unresolved = {name for name in unresolved if not links(name)}
    return {
        "empty_map": not feats,
        "unmapped": [fid for fid in ids if not any(feats[fid].get(k) for k in ("files", "reads", "writes"))],
        "without_tests": [fid for fid in ids if not feats[fid].get("tests")],
        "reads_without_writer": {
            fid: names for fid in ids if (names := sorted(unresolved.intersection(feats[fid].get("reads", ()))))
        },
    }


def affected_gaps(feats: dict, selected: dict) -> dict:
    """Surface a lost reader without reattaching it or running a stale command."""
    reasons, seeds = selected["reasons"], set(selected["data"])
    gaps = coverage_gaps(feats, reasons)

    def reached(writer: str, data: str) -> bool:
        if writer not in reasons:
            return False
        if reasons[writer]["kind"] == "co_write":
            return data in seeds and data in feats[writer]["writes"]
        return True

    # Every live read of these outputs is already reached by the forward walk.
    missing = [{"writer": check["writer"], "reader": fid, "data": check["data"]}
               for fid, entry in feats.items() if fid not in reasons
               for check in entry.get("link_checks", ()) if reached(check["writer"], check["data"])]
    if missing:
        gaps["disconnected_checks"] = sorted(missing, key=lambda v: (v["writer"], v["reader"], v["data"]))
    return gaps


def _lost_readers(history: dict, feats: dict, paths: list[str], selected: dict, gaps: dict) -> list[str]:
    """Compare only data flow from the same owners. Never select or quote a historical test."""
    graph = {}
    changed = False
    for fid, entry in history.items():
        if fid not in feats:
            continue
        if not isinstance(entry, dict):
            return []
        graph[fid] = {}
        for key in ("reads", "writes"):
            values = entry.get(key, [])
            if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
                return []
            graph[fid][key] = values
            if values != feats[fid].get(key, []):
                changed = True
    if not changed:
        return []
    owners = {fid: selected["reasons"][fid] for fid in selected["touched"] if fid in graph}
    previous = _impact(graph, paths, owners)[3]
    omitted = previous.keys() - selected["reasons"].keys()
    omitted.difference_update(row["reader"] for row in gaps.get("disconnected_checks", ()))
    return sorted(fid for fid in omitted if previous[fid]["kind"] == "read"
                  and feats[fid]["status"] in RUN_STATUSES
                  and any(cmd.strip() for cmd in feats[fid].get("tests", ())))


def select_at(ctx: Context, base: str, feats: dict, paths: list[str], *, history: dict | None = None) -> dict:
    from factory_cli import feature_sync

    if not feats or not paths:
        return select(feats, paths)
    if history is None:
        history = _features_at(ctx.project, base)
    declared = {fid: names for fid, entry in history.items()
                if isinstance(entry, dict) and isinstance(names := entry.get("files"), list)
                and all(isinstance(name, str) for name in names)}
    prior = _prior_owners(ctx.project, base, feats, paths, declared)
    result = select(feats, paths, prior=prior)
    if declared and result["unmatched"]:
        moved = feature_sync.base_moves(ctx.project, base, feats, declared, result["unmatched"])
        if moved:
            return select(feats, paths, prior={**moved, **prior})
    return result


def select_change(ctx: Context, base: str, feats: dict, paths: list[str], *, explain: bool = False) -> dict:
    """A move retains its old match and explains its destination. Never project a hypothetical file list."""
    from factory_cli import feature_sync

    history = {}
    if feats and paths:
        projected, report = feature_sync.projected(ctx, base, feats, paths)
        history = _features_at(ctx.project, base)
        result = select_at(ctx, base, projected, paths, history=history)
        if report["moves"]:
            result["moves"] = report["moves"]
            result["_sync_map"] = feature_sync.fingerprint(feats)
    else:
        result = select(feats, paths)
    if explain:
        gaps = result["coverage_gaps"] = affected_gaps(feats, result)
        lost = _lost_readers(history, feats, paths, result, gaps)
        if lost:
            gaps["lost_readers"] = lost
    return result


def affected_command(ctx: Context, base: str | None, files: list[str] | None) -> dict[str, Any]:
    feats = features.load(ctx) or {}
    changed = sorted({f.strip() for f in files if f.strip()}) if files else changed_files(ctx.project, base or "HEAD")
    if files:
        result = select(feats, changed)
        result["coverage_gaps"] = affected_gaps(feats, result)
    else:
        result = select_change(ctx, base or "HEAD", feats, changed, explain=True)
    result.pop("_sync_map", None)
    return {"changed": changed, **result}


def verify_evidence(ctx: Context, base: Any, timeout: int, chosen: dict | None = None) -> list[dict]:
    """One item per selected test command. A red command runs again on the fair base with the
    base's own tests (verify_run._Base): red there too is inconclusive, otherwise fail. No map:
    no items, so verify is unchanged."""
    from factory_cli.shell import may_pipe
    from factory_cli.verify_shell import item, run_check, run_once, run_shell

    if chosen is None:
        feats = features.load(ctx)
        if not feats:
            return []
        chosen = select_at(ctx, base.sha, feats, changed_files(ctx.project, base.sha))
    evidence = []
    for skip in chosen["skipped"]:
        why = f"status {skip['status']}" if skip["tests"] else "no tests in the map"
        evidence.append(item(f"{PREFIX}{skip['feature']}", "", "skipped", f"selected, not run: {why}"))
    pipefail = None
    for test in chosen["tests"]:
        check, command = f"{PREFIX}{test['feature']}", test["command"]
        piped = may_pipe(command)
        if piped and pipefail is None:
            pipefail = run_once("set -o pipefail", ctx.project, timeout)["result"] == "pass"
        if piped and not pipefail:
            evidence.append(item(check, command, "error", "Cannot enable pipefail in /bin/sh. "
                                 "Record the feature check without a pipe so the runner's exit is visible."))
            continue
        head = (run_check if piped else run_shell)(command, ctx.project, timeout)
        if head["result"] == "pass" and (reason := tally.empty_reason(head)):
            evidence.append(item(check, command, "skipped", reason))
            continue
        if head["result"] != "fail":
            evidence.append(item(check, command, head["result"], head["detail"]))
            continue
        before = base.run(command, timeout, keep_tests=False, check=piped)
        evidence.append(item(check, command, *judge_rerun(head, before)))
    return evidence


def judge_rerun(head: dict, before: dict) -> tuple[str, str]:
    """(result, detail) for a command red on the change, from its run on the base."""
    if before["result"] == "fail":
        return "inconclusive", (f"fails on the base too (base exit {before['code']}, change exit {head['code']}):"
                                f" {head['detail']}")
    state = f"base run did not finish ({before['detail']})"
    if before["result"] == "pass":
        empty = tally.empty_reason(before)
        state = f"base exit 0 ({empty})" if empty else "passes on the base"
    return "fail", f"{state}, fails on the change: {head['detail']}"


def _conflict_rows(entries: list[dict], *, files: bool) -> Iterator[dict[int, set[str]]]:
    """For each feature, report overlaps with later owners in the same namespace."""
    owners = defaultdict(list)
    normalized = {}
    declarations = []
    for i, entry in enumerate(entries):
        # As in pairwise comparison, leave the last entry's fields unread if it has no peers.
        if i == len(entries) - 1 and not owners:
            declarations.append([])
            break
        names = entry["files"] if files else entry["reads"] + entry["writes"]
        indexed = [(name, name) for name in names]
        if files:
            for name in names:
                _, short, key = _file_spellings(name)
                if short != name:
                    indexed.append((short, name))
                if key != short:
                    indexed.append((key, name))
                if key != name:
                    normalized[name] = key
        declarations.append(indexed)
        for key, name in indexed:
            owners[key].append((i, name))
    links = _link_index(sorted(owners))
    for i, indexed in enumerate(declarations):
        row = defaultdict(set)
        for source, name in indexed:
            for key in links(source):
                for j, other in owners[key]:
                    # Compare like spellings. A stripped glob must not see a raw ./ prefix.
                    if j > i and ((source == name and key == other)
                                  or (source == _file_key(name) and key == _file_key(other))
                                  or (source == normalized.get(name, name) and key == normalized.get(other, other))):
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
