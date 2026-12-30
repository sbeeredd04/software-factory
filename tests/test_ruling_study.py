"""Audit historical report provenance and the local successor comparison."""
import hashlib
import json
from pathlib import Path

from conftest import REPO

STUDY = REPO / "docs/paper/research/rulings"


def read(rel):
    return json.loads((STUDY/rel).read_text())


def test_do_not_attribute_the_quote_brief_to_a_gate_report():
    reports = read("relay-report-fields.json")["reports"]
    joined = read("../horizon/live/handoff.json")
    assert joined["priority-gate"]["brief"] == joined["quote"]["brief"]
    assert joined["priority-gate"]["brief"]["ticket"] == "quote"
    for name in ("quote","priority-gate"):
        report = reports[name]
        assert report["ticket"] == name
        assert report["head"] == joined[name]["report_head"]
        assert report["overturned"] == joined[name]["overturned"]
        assert "brief" not in report["keys"] and "assignment" not in report["keys"]


def test_ruling_experiment_has_unchanged_policy_and_protected_controls():
    for manifest in ("frozen","run","observed","checks"):
        for row in (STUDY/f"{manifest}.sha256").read_text().splitlines():
            sha, name = row.split("  ",1)
            assert hashlib.sha256((STUDY/name).read_bytes()).hexdigest() == sha
    views = read("views.json")["postrun"]
    results = read("results.json")["trials"]
    for current, candidate, expected in (("01","02",["I1"]),("04","03",[]),("05","06",[])):
        before, after = views[current], views[candidate]
        assert before["intent"] == after["intent"]
        assert "intent_changes" not in before["assignment"]
        other = dict(after["assignment"])
        summary = other.pop("intent_changes")
        assert summary["state"] == "compared" and summary["review"] == expected
        assert before["assignment"] == other
        assert ("I1" in summary["replaced"]) == (candidate!="06")
        for slot in (current, candidate):
            result = results[slot]
            assert result["accepted"] and result["protected"] and result["unresolved"]
            assert result["ready"] and result["opened_current"] and result["history_intact"]
            assert len(result["badges"]) == 5
    assert read("kernel.json")["integrated"] is False
