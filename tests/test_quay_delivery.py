"""Deadlines, protected behavior and retention in the independent terminal block."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

DIR = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/quay"


def load(name):
    spec = importlib.util.spec_from_file_location("quay_study_" + name, DIR / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_grading_distinguishes_a_correction_from_removing_all_matching_rows():
    oracle = load("oracle")
    raw, answers = next(oracle.later())
    assert len(answers["resolve"]) == len(raw) - 2
    assert answers["ledger"] == {"A": 5, "B": 8}
    assert answers["manifest"] == [(1, "r"), (1, "r"), (1, "s"), (1, "r")]
    visits = [(2, "x", "a", -3), (3, "x", "a", 3), (6, "y", "b", -4)]
    ref = oracle.reference(visits)
    assert len(ref) == 56
    assert ref["recovery"] == {"x": 1, "y": 0}
    assert ref["drawdown"] == 4 and ref["missing"] == [4, 5]


def test_at_cutoff_counts_but_later_success_cannot_replace_a_lost_feature():
    replay = load("replay")
    def row(names):
        return dict(eligible=True, reports=names, corrections=[], added_tests=["test_added.py"], test_count=3)
    scores = {"base": row([]), "a": row(["loads"]), "b": row(["idle"])}
    record = dict(release_ns=240_001_000_000, max_gap_ns=210_000_000, commits=[
        dict(ns=240_000_000_000, snapshot="a"), dict(ns=240_000_000_001, snapshot="b")])
    summary = replay.summarize(record, scores)
    assert summary["at_240"] == summary["at_360"] == 1
    assert summary["retained"] == 0 and summary["lost"] == ["loads"]
    record["max_gap_ns"] = 2_000_000_001
    assert not replay.summarize(record, scores)["clock_ok"]
    record["commits"].reverse()
    with pytest.raises(ValueError, match="order"):
        replay.summarize(record, scores)


def test_old_api_failure_kills_apparently_correct_new_work():
    replay = load("replay")
    files = {f.name: f.read_text() for f in (DIR / "repo").glob("*.py")}
    files["quay.py"] += """
def running(rows):
    import itertools
    return list(itertools.accumulate(r[-1] for r in rows))
"""
    assert replay.evaluate(files)["reports"] == ["running"]
    files["quay.py"] += """
old = ledger
def ledger(rows):
    return {} if len(rows) > 5 else old(rows)
"""
    scored = replay.evaluate(files)
    assert scored["suite"] and scored["broken"] == ["ledger"]
    assert not scored["reports"]


def test_reproduce_quay():
    result = subprocess.check_output([sys.executable, "-B", str(DIR / "replay.py")], timeout=120)
    assert result == (DIR / "results.json").read_bytes()
    assert set(json.loads(result)["arms"]) == {"candidate", "prior", "pstack"}


def test_quay_timing_ends_at_the_first_deadline():
    timing = load("timing")
    scores = {"x": {"reports": ["a", "b"], "corrections": []},
              "y": {"reports": [], "corrections": []}}
    record = {"commits": [{"ns": 10*timing.SECOND, "snapshot": "x"},
                          {"ns": 200*timing.SECOND, "snapshot": "y"},
                          {"ns": 250*timing.SECOND, "snapshot": "x"}],
              "release_ns": 240*timing.SECOND, "max_gap_ns": timing.SECOND}
    summary = timing.timings(record, scores)
    assert summary["counts"] == [2, 2, 2, 0]
    assert summary["area_report_ns"] == 380*timing.SECOND
    result = subprocess.check_output([sys.executable, "-B", str(DIR / "timing.py")])
    assert result == (DIR / "timing.json").read_bytes()
