"""Score the terminal signals of two observer versions on the same frozen traces."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[3] / "plugins" / "factory"


def frozen_cases(name):
    raw = (HERE / f"{name}.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if (HERE / f"{name}.sha256").read_text().split() != [digest, f"{name}.json"]:
        raise ValueError("Frozen traces or labels changed")
    return digest, json.loads(raw)["traces"]


def restore_baseline(source):
    """Undo only the trial edit in the temporary copy. Verify the whole original file."""
    patch = json.loads((HERE / "baseline.json").read_bytes())
    text = source.read_text(encoding="utf-8")
    for edit in patch["replacements"]:
        if text.count(edit["current"]) != 1:
            raise ValueError("Expected one matching trial edit")
        text = text.replace(edit["current"], edit["original"])
    if hashlib.sha256(text.encode()).hexdigest() != patch["sha256"]:
        raise ValueError("Restored observer differs from the original")
    source.write_bytes(text.encode())


def verdict(failed):
    detail = {"verdict": "fail" if failed else "pass",
              "evidence": [{"check": check, "result": "fail"} for check in failed]}
    return {"event": "verdict", "detail": detail}


def observe(module, inputs, verdicts):
    # Simulate only the documented input protocol. No recording, cache, lease or CLI.
    notes = []
    for item in inputs:
        note = module._fields(item)
        if not notes or notes[-1] != note:
            notes.append(note)
    record = {"ticket": "import", "history": [verdict(failed) for failed in verdicts]}
    result = module._summary(record, notes)
    if result["mode"] != "observe":
        raise ValueError("Expected advisory mode")
    return result["signals"]


def score(source, traces):
    spec = importlib.util.spec_from_file_location("observer", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    counts = {key: 0 for key in ("hit", "miss", "false_alarm", "quiet", "unknown")}
    results = []
    for trace in traces:
        signals = observe(module, trace["notes"], trace["verdicts"])
        category = {
            "redirect": "hit" if signals else "miss",
            "continue": "false_alarm" if signals else "quiet",
            "unknown": "unknown",
        }[trace["expected"]]
        counts[category] += 1
        results.append({"id": trace["id"], "signals": signals, "category": category})
    return {"observer_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "counts": counts, "results": results}


def replay(name="cases"):
    digest, traces = frozen_cases(name)
    with tempfile.TemporaryDirectory() as tmp:
        plugin = shutil.copytree(PLUGIN, Path(tmp) / "factory", ignore=shutil.ignore_patterns("__pycache__"))
        sys.path.insert(0, str(plugin))
        try:
            current = plugin / "factory_cli" / "studied.py"
            baseline = plugin / "factory_cli" / "before.py"
            frozen = (HERE / "observer.py.txt").read_bytes()
            if hashlib.sha256(frozen).hexdigest() != "6f7c425ab73d585557725e039adbc9ec85e5eb31b3e5ee65ea6462c70c136e70":
                raise ValueError("Studied observer changed")
            current.write_bytes(frozen)
            baseline.write_bytes(frozen)
            restore_baseline(baseline)
            return {"schema": 1, "cases_sha256": digest,
                    "baseline": score(baseline, traces), "current": score(current, traces)}
        finally:
            sys.path.pop(0)


if __name__ == "__main__":
    print(json.dumps(replay("transfer" if "--transfer" in sys.argv else "cases"), indent=2, sort_keys=True))
