"""Feature-map selection: which features a change touches, their tests in verify, and the
parallel-safety query. The rule is H20's map oracle with modules generalised to files and data;
see docs/research/factory-v2/lab/proposals/feature-map.md.
"""

from __future__ import annotations

from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from factory_cli import fair_base, features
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
    return fair_base.changed_paths(project, base)


def select(feats: dict[str, dict[str, Any]], changed: list[str]) -> dict[str, Any]:
    """Touched features, touched data, and the selected features split into run and skipped."""
    touched = sorted(f for f, e in feats.items() if any(matches(c, p) for c in changed for p in e["files"]))
    data = {d for f in touched for d in feats[f]["writes"]}
    for entry in feats.values():
        data |= {d for d in entry["reads"] + entry["writes"] if any(matches(c, d) for c in changed)}
    selected = set(touched) | {f for f, e in feats.items() if any(overlaps(d, x) for d in data for x in e["reads"] + e["writes"])}
    run = sorted(f for f in selected if feats[f]["status"] in RUN_STATUSES and feats[f]["tests"])
    skipped = [{"feature": f, "status": feats[f]["status"], "tests": len(feats[f]["tests"])}
               for f in sorted(selected) if f not in run]
    return {"touched": touched, "data": sorted(data), "selected": run, "skipped": skipped,
            "tests": [{"feature": f, "command": cmd} for f in run for cmd in feats[f]["tests"]]}


def affected_command(ctx: Context, base: str | None, files: list[str] | None) -> dict[str, Any]:
    feats = features.load(ctx) or {}
    changed = sorted({f.strip() for f in files if f.strip()}) if files else changed_files(ctx.project, base or "HEAD")
    return {"changed": changed, **select(feats, changed)}


def verify_evidence(ctx: Context, base: Any, timeout: int) -> list[dict]:
    """One item per selected test command. A red command runs again on the fair base with the
    base's own tests (verify_run._Base): red there too is inconclusive, otherwise fail. No map:
    no items, so verify is unchanged."""
    from factory_cli import verify_run  # verify_run imports this module

    feats = features.load(ctx)
    if not feats:
        return []
    chosen = select(feats, changed_files(ctx.project, base.sha))
    evidence = []
    for skip in chosen["skipped"]:
        why = f"status {skip['status']}" if skip["tests"] else "no tests in the map"
        evidence.append(verify_run.item(f"{PREFIX}{skip['feature']}", "", "skipped", f"selected, not run: {why}"))
    for test in chosen["tests"]:
        check, command = f"{PREFIX}{test['feature']}", test["command"]
        head = verify_run.run_shell(command, ctx.project, timeout)
        if head["result"] != "fail":
            evidence.append(verify_run.item(check, command, head["result"], head["detail"]))
            continue
        before = base.run(command, timeout, keep_tests=False)
        evidence.append(verify_run.item(check, command, *judge_rerun(head, before)))
    return evidence


def judge_rerun(head: dict, before: dict) -> tuple[str, str]:
    """(result, detail) for a command red on the change, from its run on the base."""
    if before["result"] == "fail":
        return "inconclusive", (f"fails on the base too (base exit {before['code']}, change exit {head['code']}):"
                                f" {head['detail']}")
    state = "passes on the base" if before["result"] == "pass" else f"base run did not finish ({before['detail']})"
    return "fail", f"{state}, fails on the change: {head['detail']}"


def _conflict(a: dict[str, Any], b: dict[str, Any]) -> dict[str, list[str]] | None:
    files = sorted({x for x in a["files"] for y in b["files"] if overlaps(x, y)}
                   | {y for x in a["files"] for y in b["files"] if overlaps(x, y)})
    data = sorted({x for x in a["reads"] + a["writes"] for y in b["reads"] + b["writes"] if overlaps(x, y)})
    return {"files": files, "data": data} if files or data else None


def parallel(feats: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Pending features that share no file or data name with in-progress work or each other."""
    pending = sorted(f for f, e in feats.items() if e["status"] == "pending")
    busy = sorted(f for f, e in feats.items() if e["status"] == "in_progress")
    pool = busy + pending
    conflicts, clash = [], {f: set() for f in pool}
    for i, a in enumerate(pool):
        for b in pool[i + 1:]:
            shared = _conflict(feats[a], feats[b])
            if shared:
                conflicts.append({"a": a, "b": b, **shared})
                clash[a].add(b)
                clash[b].add(a)
    free = [f for f in pending if not clash[f] & set(busy)]
    group: list[str] = []
    for f in free:
        if not clash[f] & set(group):
            group.append(f)
    unmapped = [f for f in pending if not (feats[f]["files"] or feats[f]["reads"] or feats[f]["writes"])]
    return {"pending": pending, "busy": busy, "conflicts": conflicts, "free": free,
            "group": group, "unmapped": unmapped}
