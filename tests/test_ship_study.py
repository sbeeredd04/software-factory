"""Recompute the public ship study without a remote, a host or Git history."""

import json
import subprocess
import sys

import pytest

from conftest import REPO

PAPER = REPO / "docs" / "paper" / "research"


@pytest.fixture(scope="module")
def study():
    raw = subprocess.check_output([sys.executable, "-B", str(PAPER / "ship.py")], text=True, timeout=90)
    result = json.loads(raw)
    assert result == json.loads((PAPER / "ship.json").read_text())
    return result


def test_ship_decisions_and_complete_blocker_sets(study):
    data = study["matrix"]
    assert data["bundles"] == 3**6 * 4**3
    assert data["decisions"] == {"ship": 16, "hold": 46640}
    assert data["ships_by_tier"] == {"absent": 4, "low": 4, "medium": 4, "high": 4}
    assert data["disagreements"] == dict(verdict=0, blockers=0, requirements=0, missing_fix=0)
    # Coefficients by number of blockers in 4 (1 + 2x)^6 (2 + 2x)^2.
    assert [data["bundles_by_blocker_count"][str(i)] for i in range(9)] == [
        16, 224, 1360, 4672, 9920, 13312, 11008, 5120, 1024,
    ]


def test_cli_holds_on_missing_or_invalid_branch_pairs(study):
    cases = study["cli_probes"]
    assert cases["all_favourable"] == dict(exit=0, verdict="ship", blockers=[])
    assert cases["no_checks"] == dict(exit=0, verdict="hold", blockers=["ci_checks"])
    assert len(cases) == 22
    for case, result in cases.items():
        if case not in ("all_favourable", "no_checks"):
            assert result == dict(exit=0, verdict="hold", blockers=["pr_open"]), case


def test_fast_docs_pass_and_ship_hold_are_compatible(study):
    assert study["fast_docs"] == dict(lane="fast", phase="integrate", verified="pass", lock_error="no_lock",
                                      report=dict(exit=0, verdict="hold", blockers=["examples_lock"]))
