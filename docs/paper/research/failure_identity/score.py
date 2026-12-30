"""Recompute the two studies. Keep results of the different decisions separate."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

from replay import check_inputs, FROZEN, HERE

KEYS = {
    "block": ("fail", "fail", "build"),
    "uncertain": ("error", "environment", "parked"),
    "repair": ("pass", "pass", "integrate"),
    "same": ("inconclusive", "pass", "integrate"),
}


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def status(run):
    assert run["verification"] == run["verdict"] and run["exit"] == 0
    evidence = run["evidence"]
    assert any(e["check"].endswith("accept-service.py") and e["result"] == "pass"
               and e["detail"] == "base exit 1; change exit 0" for e in evidence)
    item, = [e for e in evidence if e["check"] == "test"]
    return item["result"], run["verdict"], run["phase"]


def decision(expect, actual):
    check, verdict, _ = actual
    if actual == KEYS[expect]:
        return "correct"
    if expect in ("block", "uncertain") and verdict == "pass":
        return "escaped"
    if expect == "block":
        return "held_without_diagnosis"
    if expect == "uncertain":
        return "other_check_blocked" if check == "inconclusive" else "false_alarm"
    if verdict == "environment":
        return "unnecessary_hold"
    return "false_alarm" if verdict == "fail" else "wrong_evidence"


def panel(pairs, times):
    summary = {arm: Counter() for arm in ("control", "candidate")}
    rows, deltas = [], []
    for i, (pair, time) in enumerate(zip(pairs, times, strict=True)):
        key, expect = pair["id"], pair["expected"]
        assert key == time["id"] and time["order"][0] == ("candidate" if i % 2 else "control")
        assert pair["control"]["truth"] == pair["candidate"]["truth"]
        assert pair["control"]["truth"]["base"]["exit"] == 1
        assert (pair["control"]["truth"]["change"]["exit"] == 0) or expect != "repair"
        row = {"case": key, "expect": expect}
        for arm in summary:
            run = pair[arm]
            assert key == run["id"] and expect == run["expected"]
            label = decision(expect, status(run))
            row[arm] = label
            counts = summary[arm]
            counts[expect + "_total"] += 1
            counts[label] += 1
            if label == "correct":
                counts[expect + "_correct"] += 1
            if expect == "block" and run["verdict"] == "pass":
                counts["new_problem_passed"] += 1
        rows.append(row)
        deltas.append(time["candidate"]["verify"] - time["control"]["verify"])
    overhead = round(median(deltas), 3)
    return dict(n=len(rows), results=summary, rows=rows, median_verify_delta_ms=overhead,
                meets_panel_criteria=summary["candidate"]["correct"] == len(rows) and overhead <= 1000)


def score():
    check_inputs(HERE, FROZEN)
    check_inputs(HERE / "revision", {"PLAN.md", "candidate.patch", "fresh.py"})
    out = {"schema": 1}
    original = read(HERE.parent / "expectations/control.json")["controls"]
    for name, folder, count in (("first", HERE, 15), ("revision", HERE / "revision", 27)):
        runs = read(folder / "results.json")
        timing = read(folder / "timing.json")
        pairs, times = runs["pairs"], timing["pairs"]
        assert len(pairs) == len(times) == count and len(runs["controls"]) == len(original) == 5
        checks = []
        for old, new, key in zip(original, runs["controls"], ["same", "block", "block", "block", "repair"], strict=True):
            assert all(old[k] == new[k] for k in ("base", "changed", "added"))
            assert new["items"][".factory/tickets/check/examples/accept-service.py"] == "pass"
            checks.append((new["items"]["test"], new["verdict"], new["phase"]) == KEYS[key])
        out[name] = dict(correct_controls=sum(checks), initial=panel(pairs[:15], times[:15]))
        if count > 15:
            out[name]["fresh"] = panel(pairs[15:], times[15:])
            assert [pair["control"] for pair in pairs[:15]] == first
        else:
            first = [pair["control"] for pair in pairs]
    return out


if __name__ == "__main__":
    print(json.dumps(score(), indent=2, sort_keys=True))
