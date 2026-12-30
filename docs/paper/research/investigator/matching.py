"""Adversarial placement of a passing check under a shared label. No agent calls."""

import json
from pathlib import Path
import sys
from unittest.mock import patch

from fixtures import CASES, records

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "plugins/factory"))
from factory_cli import improve  # noqa: E402


def brief(rows):
    with patch.object(improve.runs, "list_runs", return_value=rows), patch.object(improve.intent, "read_entries", return_value=[]):
        return improve.report(None, brief=True)


def ticket(name, result, command):
    check = {"check": "test", "result": result, "command": command}
    event = {"event": "verdict", "detail": {"verdict": result, "evidence": [check]}}
    return {"ticket": name, "history": [event]}


def select(names, target):
    wanted = "pytest inventory"
    rows = [ticket(name, "fail", wanted) for name in ("failed-left", "failed-right")]
    rows += [ticket(name, "pass", wanted if name == target else "pytest other-" + name) for name in names]
    report = brief(rows)
    if "pytest" in json.dumps(report):
        raise ValueError("a private command appeared in the brief")
    lead, = report["recommendations"]
    return lead["evidence"]["comparison"]


def study():
    names = [f"p{i:02}" for i in range(16)]
    # Reconstruct the previous choice: first pass-only ticket in identifier order.
    cases = [{"target": target, "previous": min(names), "current": select(names, target)}
             for target in [*names, None]]
    summary = {arm: {"matched": sum(row[arm] == row["target"] for row in cases[:-1]),
                     "abstained_when_absent": cases[-1][arm] is None}
               for arm in ("previous", "current")}
    same = {case: brief(records(case)) == json.loads((HERE / case / "current.json").read_text()) for case in CASES}
    return {"schema": 1, "positions": len(names), "summary": summary, "historical_briefs_unchanged": same, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2))
