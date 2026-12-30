"""Reproduce the finite decision study and inspect critical boundary witnesses."""

import json
from pathlib import Path
import runpy

STUDY = Path(__file__).resolve().parents[1] / "docs" / "paper" / "research" / "trial_gate.py"
study = runpy.run_path(str(STUDY))


def test_trial_gate_enumeration():
    report = study["experiment"]()
    assert report["totals"] == dict(trials=5184, reject=4104, hold=1055, review=25,
                                    mismatches=0, adoption_authorized=0)
    assert report["by_metric"]["completed"] == dict(trials=576, reject=360, hold=211, review=5)
    for metric in ("developer_seconds", "elapsed_ms", "tokens", "evidence_bytes"):
        assert report["by_metric"][metric] == dict(trials=1152, reject=936, hold=211, review=5)
    assert json.dumps(report, indent=2, sort_keys=True) + "\n" == STUDY.with_suffix(".json").read_text()


def test_trial_gate_boundary_witnesses():
    def outcome(**overrides):
        point = dict(metric="developer_seconds", fresh=1, handoff=1, old=True,
                     new=True, control=True, sources=2, lost=False)
        return study["evaluate"](study["trial"](**{**point, **overrides}))

    assert outcome()["decision"] == "review"
    for edit, reason in [
        ({"fresh": 0, "handoff": 2}, "no_fresh_gain"),
        ({"handoff": 0}, "below_minimum_gain"),
        ({"old": None}, "unverified_protection:fresh"),
        ({"new": None}, "unverified_protection:fresh"),
        ({"control": False}, "missing_control"),
        ({"sources": 1}, "insufficient_sources"),
    ]:
        result = outcome(**edit)
        assert (result["decision"], result["holds"]) == ("hold", [reason])
    result = outcome(lost=True, control=False)
    assert result["gain"] == 2 and result["decision"] == "reject"
    assert result["losses"] == [{"case": "handoff", "reason": "lost_outcome"}]
    assert result["holds"] == ["missing_control"]
