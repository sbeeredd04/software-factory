"""Replay the two Mosaic histories and check their print ledger independently."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from docs.paper.research.mosaic.count import audit

STUDY = Path(__file__).resolve().parents[1] / "docs" / "paper" / "research" / "mosaic"


@pytest.fixture(scope="module")
def runs():
    result = subprocess.run([sys.executable, "-B", str(STUDY / "replay.py")],
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout)["runs"]
    assert set(rows) == {"a", "b", "c"}
    return rows


def test_both_submissions_keep_the_seed_behavior(runs):
    for name, run in runs.items():
        assert set(run["submissions"]) == {"initial", "final"}
        for phase, row in run["submissions"].items():
            expected = 7 if phase == "initial" else (9 if name == "a" else 8)
            assert row["tests"] == {"ok": True, "passed": expected}
            assert row["legacy"] == {"output": True, "unchanged": True}


def test_complete_response_and_append_history(runs):
    for name, run in runs.items():
        results = run["observer"]
        assert results["pass"] and not results["failed"], (name, results["failed"])
        stages = results["stages"]
        assert all(stage["pass"] and not stage["issues"] for stage in stages)
        assert [s["stage"].split(".")[0] for s in stages] == ["initial"] * 8 + ["final"] * 8 + ["fresh"] * 7


def test_cumulative_effects_across_upgrade_and_clean_start(runs):
    for run in runs.values():
        rows = run["observer"]["stages"]
        assert audit(rows[:16])[:3] == (16, 12, ["a/red", "relay/all", "woven/foil"])
        assert audit(rows[16:])[:3] == (7, 11, ["cover/all", "a/red"])


def test_pending_work_and_unconfirmed_prints_have_different_outcomes(runs):
    for run in runs.values():
        by_name = {row["stage"]: row["actual"] for row in run["observer"]["stages"]}
        mixed = by_name["initial.mixed"]
        assert [event["key"] for event in mixed["prints"]] == ["woven/blue", "woven/red"]
        assert mixed["response"]["status"]["woven/foil"] == "held"
        assert mixed["response"]["status"]["scene/all"] == "held"
        handoff = by_name["final.handoff"]["response"]["status"]
        assert handoff["a/red"] == "waiting" and handoff["next/all"] == "sent"
        assert by_name["final.retained"]["response"]["status"]["a/red"] == "sent"
