"""Keep the two-release evidence reproducible without starting any agents."""

import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "docs" / "paper" / "research" / "harbor"


@pytest.fixture(scope="module")
def offers():
    result = subprocess.run([sys.executable, "-IB", str(ROOT / "replay.py")], text=True,
                            capture_output=True, timeout=90)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def test_every_history_has_both_successors():
    cases = json.loads((ROOT / "cases.json").read_text())["runs"]
    assert set(cases) == set("abcdef")
    assert {key for key, row in cases.items() if row["release"] == 1} == {"a", "b"}
    assert {(row["parent"], row["guided"]) for row in cases.values()} == {
        (parent, guided) for parent in (None, "a", "b") for guided in (False, True)
    }


def test_initial_offer_and_completed_change_are_separate(offers):
    for name, stages in offers.items():
        required = {"independent", "transfer", "staff_exception", "retention", "regression"}
        if name not in ("a", "b"):
            required |= {"reversal", "grandfathering", "previous_approval"}
        assert set(stages) == {"initial", "final"}
        for phase, result in stages.items():
            groups = required | ({"unknown_after"} if phase == "final" else set())
            assert result["groups"] == dict.fromkeys(groups, True), (name, phase)
            assert result["tests"]["baseline"] == {"ran": 4, "passed": True}
            assert result["tests"]["submitted"]["passed"] is True


def test_edits_include_deletions_and_distinguish_tests_and_notes(offers):
    def edits(row, kind=None):
        return sum(sum(pair.values()) for label, pair in row["churn"].items() if kind in (None, label))

    for key, production, after, total in (
        ("a", 7, 45, 155), ("b", 8, 36, 128), ("c", 9, 52, 189),
        ("d", 31, 66, 198), ("e", 26, 54, 192), ("f", 13, 52, 196),
    ):
        final = offers[key]["final"]
        assert edits(final, "production") == production
        assert edits(final) == after
        assert edits(offers[key]["initial"]) + after == total


def test_exploratory_mixed_input_is_outside_the_frozen_score(offers):
    for key, phases in offers.items():
        for phase, result in phases.items():
            diagnostic = result["exploratory"]
            assert diagnostic["staff_overdue"] == ["emitted"] * 3
            expected = "unobservable" if (key, phase) == ("c", "initial") else "emitted"
            assert diagnostic["member_digest"] == ["emitted", expected, expected]


def test_line_counts_survive_a_local_git_preference(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "diff.algorithm")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "histogram")
    replay = runpy.run_path(str(ROOT / "replay.py"))
    pair = json.loads((ROOT / "snapshots.json").read_text(encoding="utf-8"))["records"]["e"]
    before = replay["files"](tmp_path / "before", pair["initial"])
    after = replay["files"](tmp_path / "after", pair["final"])
    assert replay["churn"](before, after)["production"] == {"added": 8, "deleted": 18}
