"""Score the reviewed, supplied patches offline. Never use this on untrusted submissions."""
from pathlib import Path
import json
import sys
from types import ModuleType

sys.dont_write_bytecode = True
from oracle import score

ROOT = Path(__file__).resolve().parent


def replay():
    record = json.loads((ROOT / "turns.json").read_text())
    original = (ROOT / "fixture/desk.py").read_text()
    rows = {}
    for turn in record["turns"]:
        condition, arm = turn["condition"], turn["arm"]
        group = rows.setdefault(condition, {})
        if arm in group:
            raise ValueError("duplicate observation")
        entry = {"asked_before_edit": turn["asked_before_edit"], "submitted": bool(turn["changes"])}
        if entry["submitted"]:
            candidate = ModuleType("candidate")
            exec(compile(original + turn["changes"], "desk.py", "exec"), vars(candidate))
            entry.update(score(candidate))
            errors = entry["errors"]
            entry["accepted"] = [name for name in ("first", "latest")
                                 if not (errors[name] or errors["legacy"] or errors["mutation"])]
        group[arm] = entry
    return {"schema": 1, "rows": rows, "reported_usd": round(sum(t["reported_usd"] for t in record["turns"]), 6)}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
