"""Check that a late question or a plausible guess cannot earn early clarification credit."""

import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1] / "docs/paper/research/desk"
SCRIPT = ROOT / "question_audit.py"
desk = runpy.run_path(str(SCRIPT))["desk"]


def inputs():
    return json.loads((ROOT / "turns.json").read_text())["turns"], json.loads((ROOT / "results.json").read_text())["rows"]


def test_reproduce_audit():
    output = subprocess.check_output([sys.executable, "-B", str(SCRIPT)])
    assert output == (ROOT / "question_audit.json").read_bytes()
    counts = json.loads(output)["historical"]
    assert counts["H64"]["sstack"] == {"first": 19, "stopped": 23}
    assert counts["H58"]["pstack"] == {"first": 3, "stopped": 1}
    points = counts["H58_transcribed_points_of_58"]
    assert points["sstack"]["delivery_only_bounds"] == [3, 6]
    assert points["pstack"]["delivery_only_bounds"] == [50, 53]


def test_replies_censored_and_late_distinguished():
    scores = desk(*inputs())
    for arm, (early, late, missing) in {
        "sstack": (2, 0, 0), "three": (2, 0, 0), "plain": (1, 1, 0), "pstack": (1, 0, 1)
    }.items():
        row = scores[arm]
        assert (row["targeted_before"], row["targeted_after"], row["no_target_recorded"]) == (early, late, missing)
        assert row["reply_received"] is row["reply_applied"] is None
        assert row["resolved_correct_without_pause"] == 3
        assert row["resolved_targeted_before"] == 0


def test_clear_but_wrong_is_not_a_success():
    turns, rows = inputs()
    rows["revised"]["sstack"]["accepted"] = ["first"]
    assert desk(turns, rows)["sstack"]["resolved_correct_without_pause"] == 2


def test_refuse_duplicate_or_disputed_turn():
    turns, rows = inputs()
    with pytest.raises(ValueError):
        desk(turns + turns[:1], rows)
    rows["conflict"]["pstack"]["asked_before_edit"] = False
    with pytest.raises(ValueError):
        desk(turns, rows)
