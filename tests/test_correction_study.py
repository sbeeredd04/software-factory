"""One executable counterexample to equating a recorded correction with a protected outcome."""

import json
import subprocess
import sys

import pytest

from conftest import REPO


@pytest.fixture(scope="module")
def histories():
    script = REPO / "docs" / "paper" / "research" / "correction.py"
    raw = subprocess.check_output([sys.executable, "-B", str(script)], text=True, timeout=240)
    assert raw == script.with_suffix(".json").read_text(encoding="utf-8")
    return json.loads(raw)["histories"]


def test_the_same_frozen_ticket_passes_everywhere(histories):
    assert len(histories) == 8
    for case in histories.values():
        assert case["keep"]["ticket"] == case["cancel"]["ticket"] == "pass"
        assert case["keep"]["after_cleanup"] == "confirmed"
        assert case["cancel"]["after_cleanup"] == "cancelled"


def test_active_and_enforced_are_separate_observations(histories):
    # Encode the expected rule ids independently of the driver's setup instructions.
    for name, active, enforced, length in (
        ("none", [], [], 0),
        ("right_text", ["I1"], [], 1),
        ("right_checked", ["I1"], ["I1"], 1),
        ("wrong_checked", ["I1"], ["I1"], 1),
        ("unlinked_text", ["I1", "I2"], ["I1"], 2),
        ("unlinked_checked", ["I1", "I2"], ["I1", "I2"], 2),
        ("replaced_text", ["I2"], [], 2),
        ("replaced_checked", ["I2"], ["I2"], 2),
    ):
        case = histories[name]
        assert case["history_length"] == length
        assert case["active"] == active
        assert case["enforced"] == enforced
        assert case["advisory"] == [rule for rule in active if rule not in enforced]


def test_both_implementations_against_the_logical_prediction(histories):
    for name, case in histories.items():
        for candidate in ("keep", "cancel"):
            observed = case[candidate]
            expected = {}
            for rule in case["enforced"]:
                wants_keep = rule == "I2" or name == "right_checked"
                expected[rule] = "pass" if wants_keep == (candidate == "keep") else "fail"
            assert observed["principles"] == expected
            assert observed["verdict"] == ("fail" if "fail" in expected.values() else "pass")
