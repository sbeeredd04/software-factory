"""The timings do not count as a win without matching outcomes."""

from pathlib import Path
import runpy

import pytest

STUDY = Path(__file__).resolve().parents[1] / "docs/paper/research/parcel/replay.py"


def test_paired_submissions_do_not_meet_the_rollout_criterion():
    result = runpy.run_path(str(STUDY))["recount"]()
    assert result["wins"] == 3
    assert result["median_saving"] == pytest.approx(-1.3470, abs=0.001)
    assert not result["consider"]


def test_process_intervals_and_identical_reports():
    study = runpy.run_path(str(STUDY))
    metrics = study["profile"]()
    assert [metrics[op]["git"] for op in ("verify", "seal")] == [99, 89]
    reports = study["report_trial"]()
    assert reports["removed"] == [21] * 6
    assert reports["seal_pct"] == pytest.approx(19.15, abs=0.01)
