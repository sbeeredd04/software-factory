"""Check the fixed routing grid and examples independently of the recorded JSON."""

import json
from pathlib import Path
import runpy

STUDY = Path(__file__).resolve().parents[1] / "docs" / "paper" / "research" / "priority.py"
study = runpy.run_path(str(STUDY))


def test_priority_study_and_owner_replay():
    result = study["experiment"]()
    assert result["runs_per_snapshot"] == 1024
    assert result["totals"] == dict(decisions=303, prerequisite=114, goal=3, wait=186, wrong_choice=0,
                                    scope_escape=0, premature=0, missed_progress=0, duplicate_or_unrelated_reads=0)
    for graph, count in [("cycle", 84), ("missing", 84), ("shared", 135)]:
        assert result["by_graph"][graph]["decisions"] == count
    trace = result["owner_reply_trace"]
    assert [entry["focused"] for entry in trace] == ["d", None, "c", "a", "b", "release", None]
    assert [entry["unrestricted"] for entry in trace] == ["other-0000"] * 7
    assert json.dumps(result, sort_keys=True, indent=2) + "\n" == STUDY.with_suffix(".json").read_text()


def test_order_and_shared_prerequisite():
    state = dict.fromkeys("abcd", "plan")
    shared = study["EDGES"]["shared"]
    for order, expected in (("forward", "c"), ("reverse", "d"), ("tied", "c")):
        output, reads = study["choose"](shared, state, order)
        assert output["ticket"] == expected
        assert reads == dict.fromkeys(["release", *"abcd"], 1)
    output, _ = study["choose"](shared, dict(state, a="parked"))
    assert output["ticket"] == "c"  # still needed for B


def test_independent_path_before_stopping_on_unresolved_branch():
    state = dict.fromkeys("abcd", "plan")
    for graph in ("cycle", "missing"):
        choose = study["choose"]
        edges = study["EDGES"][graph]
        assert choose(edges, state)[0]["ticket"] == "d"
        assert choose(edges, dict(state, d="done"))[0]["ticket"] == "b"
        stopped, _ = choose(edges, dict(state, d="done", b="done"))
        assert stopped["ticket"] is None and "offer" not in stopped
