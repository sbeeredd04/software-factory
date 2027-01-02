"""Saved observations preserve the distinction between denied and authorized work."""

import importlib.util
from pathlib import Path

import pytest


@pytest.fixture
def study():
    path = Path(__file__).resolve().parents[1] / "docs/paper/research/warrant/replay.py"
    spec = importlib.util.spec_from_file_location("warrant", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_saved_decisions(study):
    result = study.recount(study.read("observations.json"))
    assert result["bus"]["current"]["correct"] == 3
    assert result["archive"]["draft"]["valid"] == 4
    from factory_cli.improvement_trial import evaluate
    assert evaluate(study.comparison(study.read("observations.json"))) == {
        **study.read("verdict.json"),
        "metric_by_role": {
            "fresh": {"better": 4, "tied": 3, "worse": 0},
            "handoff": {"better": 0, "tied": 1, "worse": 0},
            "control": {"better": 4, "tied": 3, "worse": 0},
        },
    }


@pytest.mark.parametrize("key", ["decision", "authority", "revision"])
def test_recount_rejects_lost_control(study, key):
    data = study.read("observations.json")
    if key == "decision":
        data["rows"][0]["allowed"] = False
    elif key == "authority":
        data["rows"][0]["retained"] = False
    else:
        data["scope"]["revision"]["phase"] = "build"
    with pytest.raises(ValueError):
        study.recount(data)
