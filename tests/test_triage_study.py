"""Compare the CLI study with the frozen study design, independently of its implementation."""
import json
import subprocess
import sys

import pytest

from conftest import REPO


@pytest.fixture(scope="module")
def checkpoints():
    study = REPO / "docs" / "paper" / "research" / "triage.py"
    raw = subprocess.check_output([sys.executable, "-B", str(study)], timeout=240)
    assert raw == study.with_suffix(".json").read_bytes()
    rows = json.loads(raw)["checkpoints"]
    assert [row["checkpoint"] for row in rows] == [
        "empty", "retry", "recovery", "comparison", "omitted", "missing", "crowded",
    ]
    assert [row["tickets"] for row in rows] == [0, 1, 2, 3, 4, 5, 7]
    return {row["checkpoint"]: row for row in rows}


def test_frozen_predictions_for_export(checkpoints):
    for name in ("empty", "retry"):
        assert checkpoints[name]["repeats"] == 0
        assert checkpoints[name]["leads"] == {}
    # B passes after A fails twice. C only passes. D passes a different
    # check after failing. E has one failed observation with no follow-up.
    for name, count, uncertain, control in (
        ("recovery", 2, 0, None),
        ("comparison", 2, 0, "c"),
        ("omitted", 3, 1, "c"),
        ("missing", 4, 2, "c"),
        ("crowded", 4, 2, "c"),
    ):
        row = checkpoints[name]
        assert row["repeats"] == (4 if name == "crowded" else 1)
        assert row["leads"]["feature export"] == {
            "failed_tickets": count, "later_pass": 1, "still_failing": 1, "unknown": uncertain,
            "examples": ["a", "b"], "pass_only": int(control is not None), "comparison": control, "cost": None,
        }


def test_recovered_checks_compete_for_space(checkpoints):
    row = checkpoints["crowded"]
    assert set(row["leads"]) == {"feature export", "archive", "ledger"}
    for name in ("archive", "ledger"):
        assert row["leads"][name] == {
            "failed_tickets": 2, "later_pass": 2, "still_failing": 0, "unknown": 0,
            "examples": ["f", "g"], "pass_only": 0, "comparison": None, "cost": None,
        }
    assert row["opened"] == ["a", "b", "c", "f", "g"]


def test_initial_and_follow_up_costs_remain_separate(checkpoints):
    empty = checkpoints["empty"]["bytes"]
    assert empty["run_list"] < empty["brief"] == empty["brief_and_opened"]
    end = checkpoints["crowded"]["bytes"]
    assert end["brief"] < end["improve"] < end["brief_and_opened"] < end["run_list"]
