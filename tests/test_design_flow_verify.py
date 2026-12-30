"""Reproduce the frozen cancellation examples against the real verification kernel."""

import json
import subprocess
import sys

import pytest

from conftest import REPO


@pytest.fixture(scope="module")
def matrix():
    folder = REPO / "docs" / "paper" / "research" / "design_flow"
    observed = subprocess.check_output([sys.executable, "-B", str(folder / "verify.py")], timeout=180)
    assert observed == (folder / "verification.json").read_bytes()
    return json.loads(observed)["designs"]


def test_only_the_retry_example_detects_a_second_credit(matrix):
    assert set(matrix) == {"single", "retry"}
    for design, variants in matrix.items():
        assert set(variants) == {"once", "twice"}
        for implementation, result in variants.items():
            bad = design == "retry" and implementation == "twice"
            expected = "fail" if bad else "pass"
            assert result["verdict"] == expected
            assert result["checks"]["test"] == "pass"
            assert result["checks"][".factory/tickets/cancel/examples/accept-cancel.py"] == expected
            assert result["example_failure"] == ("duplicate stock credit" if bad else None)


def test_same_return_on_retry_can_hide_a_bad_inventory_balance(matrix):
    for variants in matrix.values():
        first = {"free": 4, "held": 1, "other": [1, "active"], "outcome": "cancelled", "total": 5}
        assert variants["once"]["trace"] == [first, first]
        assert variants["twice"]["trace"] == [first, {**first, "free": 6, "total": 7}]
