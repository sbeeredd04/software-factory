"""Cross-check the deadline analysis against individual capabilities and tiny clocks."""
import importlib.util
import json
from itertools import product
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery"
spec = importlib.util.spec_from_file_location("delivery_deadlines", HERE / "deadlines.py")
deadlines = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deadlines)


def trace(gap, *events):
    return {"max_gap_ns": gap, "observations": [
        {"ns": t, "credit": c, "total": 3} for t, c in events
    ]}


def test_stored_report_and_first_passage_integral():
    report = deadlines.study()
    assert (HERE / "deadlines.json").read_text() == json.dumps(report, indent=2, sort_keys=True) + "\n"
    horizon = report["horizon_ns"]
    groups = report["groups"]
    original = json.loads((HERE / "results.json").read_text())["products"]
    bundle = json.loads((HERE / "overload.json").read_text())["arms"]
    for name, runs in {**original, "overload": bundle}.items():
        assert runs.keys() == groups[name]["arms"].keys()
        for arm, run in runs.items():
            # On these nondecreasing traces, integrate each score level separately.
            events = run["observations"]
            counts = [event["credit"] for event in events]
            assert counts == sorted(counts)
            area = sum(horizon - next(e["ns"] for e in events if e["credit"] >= level)
                       for level in range(1, counts[-1] + 1))
            assert groups[name]["arms"][arm]["area_capability_ns"] == area
    for name, cases in [("dispatch_kiosk", ["dispatch", "kiosk"]), ("separate_all", list(original))]:
        for arm, data in groups[name]["arms"].items():
            assert data["area_capability_ns"] == sum(
                groups[case]["arms"][arm]["area_capability_ns"] for case in cases)
    for group in groups.values():
        for key in ("observed", "one_gap"):
            assert sum(group[key]["durations_ns"].values()) == horizon


def possible_scores(run, t):
    """Brute force all ordered shifts, even when adjacent timing windows overlap."""
    events = run["observations"]
    times = [e["ns"] for e in events]
    windows = [range(max(0, end - run["max_gap_ns"]), end + 1) for end in times]
    possible = set()
    for shifted in product(*windows):
        if list(shifted) == sorted(shifted):
            passed = sum(tick <= t for tick in shifted)
            possible.add(events[passed - 1]["credit"] if passed else 0)
    return possible


def test_integrals_and_comparison_by_nanosecond_with_drops_and_tied_times():
    horizon = 8
    s = trace(2, (1, 1), (2, 0), (5, 2), (7, 1), (7, 3), (8, 0))
    p = trace(1, (0, 1), (4, 2), (8, 3))
    comparison = deadlines.compare({"sstack": [s], "pstack": [p]}, horizon)
    for arm, run in (("sstack", s), ("pstack", p)):
        values = [possible_scores(run, t) for t in range(horizon)]
        data = comparison["arms"][arm]
        assert data["low_area_capability_ns"] == sum(map(min, values))
        assert data["high_area_capability_ns"] == sum(map(max, values))
    assert comparison["arms"]["sstack"]["area_capability_ns"] == 1 + 2 * 2 + 3
    assert comparison["arms"]["pstack"]["area_capability_ns"] == 4 + 4 * 2
    assert deadlines.scores(s, horizon) == (0, 0, 0)
    assert deadlines.scores(p, horizon) == (3, 3, 3)
    for key, gap in [("observed", False), ("one_gap", True)]:
        intervals = comparison[key]["intervals"]
        for t in range(horizon):
            left, right = [possible_scores(r if gap else dict(r, max_gap_ns=0), t) for r in (s, p)]
            signs = {"win" if a > b else "loss" if a < b else "tie" for a in left for b in right}
            expected = next(iter(signs)) if len(signs) == 1 else "ambiguous"
            assert [i["result"] for i in intervals if i["start_ns"] <= t < i["end_ns"]] == [expected]


@pytest.mark.parametrize("ticks", [(3, 2), (-1, 3), (0, 9), (0, 1.5)])
def test_invalid_time_is_rejected_before_sorting(ticks):
    invalid = trace(1, *((t, 1) for t in ticks))
    with pytest.raises(ValueError, match="observation time"):
        deadlines.compare({"sstack": [invalid], "pstack": [trace(0)]}, horizon=8)
