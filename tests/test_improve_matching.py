"""Which passing ticket, if any, actually exercises both failed examples?"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from factory_cli import improve
from test_improve import _commands


def _row(name, *events):
    return {"ticket": name, "history": list(events)}


def evidence(monkeypatch, records, *, brief=True, focus=None):
    monkeypatch.setattr(improve.runs, "list_runs", lambda _: records)
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    report = improve.report(None, brief=brief, ticket=focus)
    assert "private" not in json.dumps(report)
    lead, = report["recommendations"]
    return lead["evidence"]


A = "pytest private/inventory"
B = "pytest private/payments"


@pytest.mark.parametrize("brief", [True, False])
def test_compare_the_failed_command_not_the_first_passing_label(monkeypatch, brief):
    records = [_row(k, _commands("fail", A)) for k in ("left", "right")]
    records += [_row("a-other", _commands("pass", B)), _row("b-both", _commands("pass", B, A)),
                _row("z-exact", _commands("pass", A))]
    for order in (records, list(reversed(records))):
        item = evidence(monkeypatch, order, brief=brief)
        assert item["pass_only"] == 3 and item["comparison"] == "z-exact"
    assert evidence(monkeypatch, records[:-1], brief=brief)["comparison"] == "b-both"
    assert evidence(monkeypatch, records[:-2], brief=brief)["comparison"] is None


def test_require_coverage_of_both_examples_and_all_failed_commands(monkeypatch):
    failed, fixed = _commands("fail", A), _commands("pass", A)
    records = [_row("a", failed), _row("b", failed, fixed), _row("z", failed, _commands("fail", B)),
               _row("old", fixed)]
    assert evidence(monkeypatch, records, focus="a")["comparison"] == "old"
    assert evidence(monkeypatch, records, focus="z")["comparison"] is None
    records.append(_row("covers", _commands("pass", B, A)))
    result = evidence(monkeypatch, records, focus="z")
    assert result["examples"] == ["z", "b"] and result["comparison"] == "covers"


@pytest.mark.parametrize("missing", [None, "", " ", False, []])
def test_commandless_and_malformed_records_cannot_match_named_failures(monkeypatch, missing):
    records = [_row("left", _commands("fail", A)), _row("right", _commands("fail", missing)),
               _row("good", _commands("pass", A)), _row("other", _commands("pass", ""))]
    assert evidence(monkeypatch, records)["comparison"] is None


def test_duplicate_pass_records_must_agree_about_the_command(monkeypatch):
    records = [_row(k, _commands("fail", A)) for k in ("left", "right")]
    records += [_row("same", _commands("pass", cmd)) for cmd in (A, B)]
    for order in (records, list(reversed(records))):
        item = evidence(monkeypatch, order)
        assert item["comparison"] is None and item["failed_tickets"] == 2


def test_distractor_placement_and_original_briefs_replay():
    path = Path(__file__).resolve().parents[1] / "docs/paper/research/investigator/matching.py"
    output = subprocess.check_output([sys.executable, "-B", str(path)], timeout=15)
    assert output == path.with_suffix(".json").read_bytes()
    result = json.loads(output)
    assert result["positions"] == 16
    assert result["summary"] == {
        "previous": {"matched": 1, "abstained_when_absent": False},
        "current": {"matched": 16, "abstained_when_absent": True},
    }
    assert result["historical_briefs_unchanged"] == {"control": True, "fresh": True, "handoff": True}


@pytest.mark.parametrize("focus_recovered", [False, True])
def test_focused_peer_cannot_hide_an_eligible_comparison(monkeypatch, focus_recovered):
    fail, passed = _commands("fail", A), _commands("pass", A)
    other = _commands("fail", B)
    target = _row("target", fail, passed) if focus_recovered else _row("target", fail)
    first = _row("first", other, other) if focus_recovered else _row("first", other, _commands("pass", B))
    records = [first, target, _row("peer", fail), _row("ok", passed)]
    for order in (records, list(reversed(records))):
        item = evidence(monkeypatch, order, focus="target")
        assert item["examples"] == ["target", "peer"] and item["comparison"] == "ok"
        assert item["failed_tickets"] == 3 and item["later_pass"] == 1
        assert evidence(monkeypatch, order, brief=False)["comparison"] is None
        brief = evidence(monkeypatch, order)
        if focus_recovered:  # The first open failure is on the other command. Keep it first.
            assert brief["examples"] == ["first", "target"] and brief["comparison"] is None
        else:
            assert brief["examples"] == ["peer", "target"] and brief["comparison"] == "ok"


def test_brief_skips_an_unrelated_recovery_only_with_one_covering_pass(monkeypatch):
    fail, passed = _commands("fail", A), _commands("pass", A)
    other = _commands("fail", B)
    records = [_row("window", fail, fail), _row("calendar", other, _commands("pass", B)),
               _row("overnight", fail), _row("clean", passed)]
    item = evidence(monkeypatch, records)
    assert item["examples"] == ["window", "overnight"] and item["comparison"] == "clean"
    ambiguous = evidence(monkeypatch, records + [_row("clean", _commands("pass", B))])
    assert ambiguous["examples"] == ["window", "calendar"] and ambiguous["comparison"] is None
    preferred = evidence(monkeypatch, records + [_row("both", _commands("pass", A, B))])
    assert preferred["examples"] == ["window", "calendar"] and preferred["comparison"] == "both"


def test_brief_keeps_the_repeat_even_when_a_later_open_case_has_a_match(monkeypatch):
    c = "pytest private/uploads"
    records = [_row("resume", _commands("fail", A), _commands("fail", A, B)),
               _row("avatar", _commands("fail", c), _commands("pass", c)),
               _row("backup", _commands("fail", B), _commands("pass", B)),
               _row("convert", _commands("fail", c)),
               _row("render", _commands("pass", c)), _row("partial", _commands("pass", B))]
    for order in (records, list(reversed(records))):
        split = order + [_row("direct", _commands("pass", A))]
        item = evidence(monkeypatch, split)
        assert item["examples"] == ["resume", "avatar"] and item["comparison"] is None
        assert evidence(monkeypatch, split, focus="convert")["comparison"] == "render"

        joint = order + [_row("direct", _commands("pass", A, B))]
        item = evidence(monkeypatch, joint)
        assert item["examples"] == ["resume", "backup"] and item["comparison"] == "direct"
        index = evidence(monkeypatch, joint, brief=False)
        assert index["examples"] == ["resume", "avatar"] and index["comparison"] is None


def test_one_pass_must_cover_both_focused_examples(monkeypatch):
    fail, passed = _commands("fail", A), _commands("pass", A)
    other, checked = _commands("fail", B), _commands("pass", B)
    records = [_row("target", fail), _row("peer", fail), _row("a", _commands("fail", "x"), _commands("pass", "x")),
               _row("b", other, checked), _row("left", passed), _row("right", checked)]
    initial = evidence(monkeypatch, records, focus="target")
    assert initial["examples"] == ["target", "peer"] and initial["comparison"] == "left"
    records.append(_row("both", _commands("pass", A, B)))
    matched = evidence(monkeypatch, records, focus="target")
    assert matched["examples"] == ["target", "b"] and matched["comparison"] == "both"


def test_recovered_focus_does_not_use_two_recoveries_to_explain_an_unrelated_failure(monkeypatch):
    fail, passed = _commands("fail", A), _commands("pass", A)
    records = [_row("target", fail, passed), _row("again", fail, passed), _row("open", _commands("fail", B)),
               _row("ok", passed)]
    item = evidence(monkeypatch, records, focus="target")
    assert item["examples"] == ["target", "open"] and item["comparison"] is None
