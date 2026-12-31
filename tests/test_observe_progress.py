"""The observer never decides whether a session should continue."""
import copy
import json
import runpy

import pytest

from conftest import REPO

tool = runpy.run_path(str(REPO/"scripts/observe_progress.py"))
compare, read_scope = tool["compare"], tool["read_scope"]


def state(*history):
    return dict(ticket="demo", scope="abc", session="solo", content="source", notes=[],
                history=list(history))


def event(kind, **detail):
    return {"event":kind, "detail":detail}


def test_shadow_separates_context_from_activity():
    old = state()
    assert compare(old, old)["signal"] == "no_new_evidence"
    for key in ("ticket", "session", "scope"):
        assert compare(old, {**old, key:"elsewhere"})["signal"] == "unknown"
    assert compare(old, {**old, "content":"new"})["signal"] == "change_to_check"
    assert compare(old, {**old, "notes":["refutation"]})["signal"] == "reported_investigation"
    assert compare(old, {**old, "notes":[]})["signal"] == "no_new_evidence"
    assert compare(old, None)["signal"] == "unknown"
    assert compare(state(event("claimed")), old)["signal"] == "unknown"


@pytest.mark.parametrize("code,outcome", [(0,"finished"),(3,"failed")])
def test_terminal_receipts_need_a_matching_start(code, outcome):
    start = event("job", job="sync", state="started")
    end = event("job", job="sync", state=outcome, exit_code=code)
    assert compare(state(), state(start))["signal"] == "pending_jobs"
    assert compare(state(start), state(start,end))["signal"] == "reported_job_result"
    assert compare(state(), state(end))["signal"] == "unknown"
    assert compare(state(start,end), state(start,end,end))["signal"] == "no_new_evidence"
    assert compare(state(start), state(start,event("job",job="sync",state=outcome,exit_code=True)))["signal"] == "unknown"


def test_shape_and_result_of_check_matter_but_log_noise_does_not():
    def check(result, detail):
        return event("verdict", **{"from":"verify","verdict":result,
            "evidence":[dict(check="unit",result=result,detail=detail)]})
    original, retry, passed = check("fail","private"), check("fail","second"), check("pass","ok")
    assert compare(state(original),state(original,retry))["signal"] == "no_new_evidence"
    assert compare(state(original),state(original,passed))["signal"] == "verdict_changed"
    response = event("advanced", **{"from":"parked","answer":"private"})
    strike = event("struck", text="answer", instead="private")
    for item in (response, strike):
        current = state(item)
        prior = copy.deepcopy(current)
        result = compare(state(), current)
        assert "private" not in json.dumps(result)
        assert result["signal"] == "decision_to_check" and prior == current


def test_digest_is_scoped_and_content_sensitive(tmp_path):
    file = tmp_path/"cost"
    file.write_text("0")
    old = read_scope(tmp_path, ["cost"])
    file.touch()
    assert old == read_scope(tmp_path, ["cost"])
    file.write_text("1")
    assert old != read_scope(tmp_path, ["cost"])
    (tmp_path/"link").symlink_to(file)
    for arg in ("absent","link","../cost",".git/config",".factory/file",str(file)):
        with pytest.raises(ValueError):
            read_scope(tmp_path,[arg])


def test_evidence_limits_are_preserved():
    results = json.loads((REPO/"docs/paper/research/activity/shadow/results.json").read_text())
    for phase in ("build","verify"):
        data = results["phases"][phase]
        assert data["same_decisions"] and data["same_product_and_transitions"]
        pairs = data["pairs"]
        cases = [p for p in pairs if p["action"] in ("side_edit","side_touch","source_touch")]
        assert len(cases) == 10
        assert all(r["decision"] == "block" and r["signal"] == "no_new_evidence" for r in cases)
        assert [p["signal"] for p in pairs if p["action"] == "source_edit"] == ["change_to_check"]*2
        for action in ("undeclared_dependency","read_without_note"):
            assert [p["signal"] for p in pairs if p["action"] == action] == ["no_new_evidence"]

def test_read_all_reports_on_scope_and_ignore_changes_of_plan(project, cli):
    from test_runs import T, start, git
    from test_progress import add, cache
    git(project,"switch","-c","feat/x")
    start(cli, project)
    src = project/"src"
    src.mkdir()
    file = src/"charges.py"
    file.write_text("amount = 1")
    def read():
        value = tool["observe"](src,T,"No blanks",["charges.py"])
        assert value is not None
        return value
    before = read()
    assert add(cli, project, criterion="No blanks", outcome="refuted", next="Try VAT")[0] == 0
    assert add(cli, project, criterion="Elsewhere")[0] == 0
    after = read()
    assert compare(before,after)["signal"] == "reported_investigation"
    assert add(cli, project, criterion="No blanks", outcome="refuted", next="Try a tax report")[0] == 0
    assert compare(after,read())["signal"] == "no_new_evidence"
    cache(project).write_text("not a recorded observation")
    assert tool["observe"](src,T,"No blanks",["charges.py"]) is None


@pytest.mark.parametrize("reported, reread", [
    ("STRASSE   closed", "Straße closed"),
    ("Straße closed", "  STRASSE\t  closed  "),
])
def test_pasted_criterion_matches_reports_and_readings(project, cli, reported, reread):
    from test_progress import add, cache
    from test_runs import T, git, record_file, start

    git(project, "switch", "-c", "feat/x")
    start(cli, project)

    def read(criterion):
        return tool["observe"](project, T, criterion, ["README.md"])

    before = read("Straße closed")
    other = read("Straßeclosed")
    note = dict(criterion=reported, outcome="refuted")
    assert add(cli, project, **note)[0] == 0
    paths = (record_file(project), cache(project))
    saved = [path.read_bytes() for path in paths]
    after = read(reread)
    assert compare(before, after)["changes"] == ["reported_investigation"]
    assert compare(other, read("Straßeclosed"))["signal"] == "no_new_evidence"
    assert compare(other, after)["signal"] == "unknown"
    assert [path.read_bytes() for path in paths] == saved

    assert add(cli, project, **note, next="Check a different route")[0] == 0
    assert add(cli, project, criterion=reported, outcome="deferred")[0] == 0
    assert compare(after, read("Straße closed"))["signal"] == "no_new_evidence"


def test_owner_boundaries_and_repeated_answers():
    orig = state()
    for boundary in ("taken_over", "released", "claimed"):
        assert compare(orig, state(event(boundary)))["signal"] == "unknown"
    decision = event("advanced", **{"from":"parked","answer":"yes"})
    assert compare(state(decision), state(decision,decision))["signal"] == "decision_to_check"


def test_failed_integration_does_not_permanently_hide_new_work(tmp_path):
    check = event("verdict", **{"from":"integrate","verdict":"fail","check":"ci"})
    prior = state(check)
    assert compare(prior, dict(prior,content="changed"))["signal"] == "change_to_check"
    (tmp_path/"present").write_text("1")
    with pytest.raises(ValueError):
        read_scope(tmp_path,["present","missing"])


def test_new_note_after_release_and_reclaim_remains_incomparable():
    before = state()
    after = state(event("released"), event("claimed"))
    after["notes"] = ["additional-refutation"]
    assert compare(before, after) == {"schema": 1, "signal": "unknown", "changes": []}
