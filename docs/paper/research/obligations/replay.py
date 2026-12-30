"""Compare two handoff predicates against a finite model of retained obligations."""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[3] / "plugins" / "factory"
TASKS = ("Count trips", "Count transfers")
OTHER = (("constraints", "Stay offline"), ("decisions", "Exclude tests"), ("jobs", "replay-trips"))
SCOPE = ("objective", "criteria", "protected")
STATES = tuple(product(range(3), range(3), range(8)))


def obligations(state):
    # Bits 0..2 represent individual commitments. A task in either list owns one bit.
    first, second, commitments = state
    return commitments | (bool(first) << 3) | (bool(second) << 4)


def document(state, mask):
    first, second, commitments = state
    tasks = list(zip(TASKS, (first, second)))
    brief = {
        "objective": "Report fares" if mask & 1 else "Report demand",
        "criteria": ["Transfers", "Trips"] if mask & 2 else ["Trips", "Transfers"],
        "protected": ["Keep receipts"] if mask & 4 else ["Keep refunds"],
        "remaining": [name for name, status in tasks if status == 1],
        "completed": [name for name, status in tasks if status == 2],
        "next": "Inspect the report",
    }
    for index, (field, item) in enumerate(OTHER):
        if commitments & (1 << index):
            brief[field] = [item]
    return {"brief": brief}


def expected_items(before, mask, lost):
    items = {(field, "") for bit, field in enumerate(SCOPE) if mask & (1 << bit)}
    items.update(item for bit, item in enumerate(OTHER) if lost & (1 << bit))
    for index, task in enumerate(TASKS):
        if lost & (1 << (index + 3)):
            items.add(("remaining" if before[index] == 1 else "completed", task))
    # Each item appears at most once in this model. Its occurrence index is zero.
    return {(field, text, 0) for field, text in items}


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def restore(current, patch):
    # Replace one-based line ranges in reverse order to keep the original offsets.
    raw = current.read_bytes()
    if sha256(raw).hexdigest() != patch["current_sha256"]:
        raise ValueError("The source has changed since this comparison")
    lines = raw.decode().splitlines(keepends=True)
    for edit in reversed(patch["edits"]):
        start = edit["start"] - 1
        lines[start:start + edit["remove"]] = [s + "\n" for s in edit["restore"]]
    original = "".join(lines).encode()
    if sha256(original).hexdigest() != patch["baseline_sha256"]:
        raise ValueError("Restored source differs from the baseline")
    path = current.with_name("before.py")
    path.write_bytes(original)
    return path


def compare(previous, current):
    docs = {(state, mask): document(state, mask) for state, mask in product(STATES, range(8))}
    for doc in docs.values():
        previous._brief(doc["brief"])
        current._brief(doc["brief"])
    groups = {}
    counts = {version: dict(hit=0, miss=0, false_alarm=0, quiet=0) for version in ("baseline", "current")}
    mismatches = 0
    for a, b, mask in product(STATES, STATES, range(8)):
        lost = obligations(a) & ~obligations(b)
        expected = bool(mask or lost)
        group = ("both" if lost else "scope_only") if mask else ("loss_only" if lost else "allowed")
        row = groups.setdefault(group, dict(pairs=0, baseline=0, current=0))
        row["pairs"] += 1
        before, after = docs[a, 0], docs[b, mask]
        original = previous._scope_changed(before, after)
        changes = current._changes(before, after)
        mismatches += changes != expected_items(a, mask, lost)
        for version, alert in (("baseline", original), ("current", bool(changes))):
            row[version] += alert
            category = ("hit" if alert else "miss") if expected else ("false_alarm" if alert else "quiet")
            counts[version][category] += 1
    return dict(states=len(STATES), masks=8, groups=groups, counts=counts,
                current_item_mismatches=mismatches)


def replay(*, live: bool = False):
    patch = json.loads((HERE / "baseline.json").read_bytes())
    with tempfile.TemporaryDirectory() as tmp:
        plugin = shutil.copytree(PLUGIN, Path(tmp) / "factory", ignore=shutil.ignore_patterns("__pycache__"))
        current = plugin / "factory_cli" / "assignment.py"
        snapshot = plugin / "recorded.py"
        shutil.copyfile(HERE / "assignment.snapshot", snapshot)
        previous = restore(snapshot, patch)
        selected = current if live else snapshot
        source_hash = sha256(selected.read_bytes()).hexdigest()
        sys.path.insert(0, str(plugin))
        try:
            result = compare(load_module(previous), load_module(selected))
        finally:
            sys.path.pop(0)
    return dict(schema=1, baseline_sha256=patch["baseline_sha256"], current_sha256=source_hash,
                **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="judge the current implementation against the same model")
    print(json.dumps(replay(live=parser.parse_args().live), indent=2, sort_keys=True))
