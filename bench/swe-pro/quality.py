"""Deterministic quality measures of one captured patch, against the task's gold patch.

No model calls. Every measure reads only the unified diff the agent produced
(`agent/model.patch`) and the upstream fix (`solution/gold_patch.diff`). Test files are kept
apart: writing tests is not scope creep, and the hidden tests replace them at grading.
"""
from __future__ import annotations

import re
from pathlib import Path

TEST_PATH = re.compile(r"(^|/)(tests?|__tests__|spec|testdata)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$")
COMMENT = {
    ".py": re.compile(r"^\s*#"), ".sh": re.compile(r"^\s*#"), ".rb": re.compile(r"^\s*#"),
    ".yml": re.compile(r"^\s*#"), ".yaml": re.compile(r"^\s*#"),
    ".js": re.compile(r"^\s*(//|/\*|\*)"), ".jsx": re.compile(r"^\s*(//|/\*|\*)"),
    ".ts": re.compile(r"^\s*(//|/\*|\*)"), ".tsx": re.compile(r"^\s*(//|/\*|\*)"),
    ".go": re.compile(r"^\s*(//|/\*|\*)"), ".java": re.compile(r"^\s*(//|/\*|\*)"),
}
DEBUG = re.compile(r"\bconsole\.(log|debug)\(|\bfmt\.Print(ln|f)?\(|\bpdb\.set_trace\(|\bbreakpoint\(\)|\bdebugger;")
MARKER = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
# A gold-relative size above this counts as bloated. Fixed before any scored run.
BLOAT_RATIO = 3.0


def parse(diff: str) -> dict[str, dict]:
    """Per file: added and removed lines, and whether the file is new or deleted."""
    files: dict[str, dict] = {}
    current = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            parts = line.split(" b/", 1)
            current = files.setdefault(parts[1] if len(parts) == 2 else line, {"added": [], "removed": 0, "new": False})
        elif current is None:
            continue
        elif line.startswith("new file mode"):
            current["new"] = True
        elif line.startswith("+++") or line.startswith("---"):
            continue
        elif line.startswith("+"):
            current["added"].append(line[1:])
        elif line.startswith("-"):
            current["removed"] += 1
    return files


def is_test(path: str) -> bool:
    return bool(TEST_PATH.search(path))


def _changed(files: dict[str, dict]) -> int:
    return sum(len(f["added"]) + f["removed"] for f in files.values())


def measure(model_diff: str, gold_diff: str | None) -> dict:
    model = parse(model_diff)
    code = {p: f for p, f in model.items() if not is_test(p)}
    added = [(p, line) for p, f in code.items() for line in f["added"]]
    comments = sum(1 for p, line in added if (rx := COMMENT.get(Path(p).suffix)) and rx.match(line))
    out = {
        "files_changed": len(code),
        "test_files_changed": len(model) - len(code),
        "new_files": sum(f["new"] for f in code.values()),
        "lines_changed": _changed(code),
        "comment_lines_added": comments,
        "comment_ratio": round(comments / len(added), 3) if added else 0.0,
        "debug_lines_added": sum(bool(DEBUG.search(line)) for _, line in added),
        "markers_added": sum(bool(MARKER.search(line)) for _, line in added),
    }
    if gold_diff is not None:
        gold = {p: f for p, f in parse(gold_diff).items() if not is_test(p)}
        gold_lines = _changed(gold)
        out["gold_lines_changed"] = gold_lines
        out["size_ratio"] = round(out["lines_changed"] / gold_lines, 2) if gold_lines else None
        out["files_outside_gold"] = sorted(set(code) - set(gold))
        out["gold_files_missed"] = sorted(set(gold) - set(code))
    return out


def clean(q: dict) -> bool:
    """Pre-registered: a patch is clean when it is not bloated against gold and adds no debug
    output and no TODO-style markers. Scope (files outside gold) is reported, not scored."""
    ratio = q.get("size_ratio")
    return (ratio is None or ratio <= BLOAT_RATIO) and not q["debug_lines_added"] and not q["markers_added"]


def for_trial(trial: Path, task: Path | None) -> dict:
    patch = trial / "agent" / "model.patch"
    gold = task / "solution" / "gold_patch.diff" if task else None
    model_diff = patch.read_text(errors="replace") if patch.exists() else ""
    gold_diff = gold.read_text(errors="replace") if gold and gold.exists() else None
    q = measure(model_diff, gold_diff)
    q["clean"] = clean(q)
    return q
