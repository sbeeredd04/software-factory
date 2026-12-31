"""Current behavior is a claim about selected commands on a particular patch."""

from __future__ import annotations

import json

from conftest import PLUGIN
from factory_cli import assume, binding, feature_evidence, feature_select, improve, runs
from factory_cli.common import Context, FactoryError
from test_features import _verify_project, add
from test_improve import _verdict


def call(cli, project, *args):
    code, result, _ = cli(project, *args)
    assert code == 0, result
    return result


def test_line_lookup_and_boundaries(cli, project):
    (project / "order.py").write_text("class Sale:\n    def total(self):\n        return 2\n")
    add(cli, project, "sale", "--file", "order.py")
    args = ("feature", "coverage")
    details = call(cli, project, *args, "--file", "./order.py", "--line", "3")["files"]["order.py"]
    assert details["owners"] == ["sale"]
    assert [s["name"] for s in details["symbols"]] == ["Sale", "total"]
    assert details["range"] == [1, 3] and details["line"] == 3
    for extra in (("--line", "1"), ("--file", "order.py", "--line", "0"),
                  ("--file", "order.py", "--line", "4"), ("--file", "unknown.py", "--line", "1")):
        assert cli(project, *args, *extra)[0] == 1
    assert "order.py" in call(cli, project, *args, "--all")["files"]


def test_current_pass_survives_read_only_queries_but_not_code_or_check_edits(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "fare", "--status", "verified", "--file", "value.txt", "--writes", "price",
        "--test", "test -s value.txt", "--test", "grep -qx new value.txt")
    add(cli, project, "receipt", "--status", "shipped", "--reads", "price", "--writes", "lines")
    add(cli, project, "export", "--status", "shipped", "--reads", "lines", "--test", "test -e value.txt")
    args = ("feature", "evidence", "t2")
    assert call(cli, project, *args)["state"] == "unverified"
    data = call(cli, project, "verify", "t2", "--session", "s")
    assert data["verdict"] == "pass", data
    assert data["feature_checks"]["counts"] == {"pass": 2, "skipped": 1}
    report = call(cli, project, *args)
    assert report["state"] == "current" and "grep" not in json.dumps(report), report
    assert report["checks"] == {"fare": "pass", "receipt": "skipped", "export": "pass"}
    assert report["reasons"]["export"]["via"] == "receipt"
    assert report["coverage_gaps"]["without_tests"] == ["receipt"]
    (project / "value.txt").write_text("wrong\n")
    changed = call(cli, project, *args)
    assert changed["state"] == "stale" and changed["checks"] == {}
    (project / "value.txt").write_text("new\n")
    assert call(cli, project, *args)["state"] == "current"
    call(cli, project, "feature", "update", "export", "--test", "touch unauthorized")
    assert call(cli, project, *args)["state"] == "stale"
    assert not (project / "unauthorized").exists()


def test_latest_failure_does_not_reuse_a_green_verdict(cli, project, monkeypatch):
    _verify_project(cli, project, example=True)
    add(cli, project, "fare", "--status", "verified", "--file", "value.txt", "--test", "grep -qx old value.txt")
    data = call(cli, project, "verify", "t2", "--session", "s")
    assert data["verdict"] == "fail" and "improvement" not in data
    assert data["feature_checks"]["counts"] == {"fail": 1}
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["state"] == "unverified" and report["verdict"] == "fail"
    assert report["last_failed"] == ["fare"]
    manual = _verdict("pass", ("feature fare", "pass"))
    real = {"event": "verdict", "detail": {"verdict": "pass", "kernel_checks": True}}
    for latest in [manual, _verdict("fail"), {"event": "advanced", "phase": "verify"},
                   {"event": assume.VERIFYING, "phase": "verify"}, {"event": "rerun", "detail": {"verdict": "flaky"}}]:
        monkeypatch.setattr(runs, "load", lambda *_: {"history": [real, latest]})
        assert feature_evidence.report(Context(project, PLUGIN), "t2")["state"] == "unverified"


def test_absent_or_partial_checks_cannot_count_as_pass():
    selection = {"selected": ["a"], "skipped": [], "tests": [{"feature": "a", "command": c} for c in ("x", "y")]}
    row = {"check": "feature a", "command": "x", "result": "pass"}
    for rows in ([], [row], [row, row], [row, {**row, "command": "z"}]):
        assert feature_evidence._results(selection, rows) == {"a": "unknown"}
    assert feature_evidence._results(selection, [row, {**row, "command": "y", "result": "inconclusive"}]) == {
        "a": "inconclusive"}


def test_advisor_requires_a_current_repeat_and_comparable_pass(project, monkeypatch):
    ctx = Context(project, PLUGIN)
    failure = _verdict("fail", ("test", "fail"))
    rows = failure["detail"]["evidence"]
    history = [{"ticket": "today", "history": [failure, failure]}]
    monkeypatch.setattr(runs, "list_runs", lambda _: history)
    assert not improve.on_failure(ctx, "today", rows)
    history.append({"ticket": "earlier", "history": [failure]})
    assert not improve.on_failure(ctx, "today", rows)
    history.append({"ticket": "control", "history": [_verdict("pass", ("test", "pass"))]})
    assert improve.on_failure(ctx, "today", rows) == {
        "check": "test", "examples": ["today", "earlier"], "comparison": "control",
        "action": "sstack improve --brief --ticket today --check test"}
    assert not improve.on_failure(ctx, "today", [{"check": "different", "result": "fail"}])
    history[0]["history"] = [failure]
    assert improve.on_failure(ctx, "today", rows)["check"] == "test"

    def corrupt(_):
        raise FactoryError("corrupt_json", "Bad unrelated history")
    monkeypatch.setattr(runs, "list_runs", corrupt)
    assert not improve.on_failure(ctx, "today", rows)


def test_link_check_requires_prior_assignment_and_actual_reader_result(cli, project):
    _verify_project(cli, project, example=True)
    test = "grep -qx new value.txt"
    add(cli, project, "fare", "--status", "shipped", "--file", "value.txt", "--writes", "total")
    add(cli, project, "receipt", "--status", "verified", "--reads", "total", "--test", test)
    assign = ("feature", "link", "fare", "receipt", "--data", "total")
    call(cli, project, *assign, "--test", test)
    graph = call(cli, project, "feature", "coverage", "--all")["graph"]
    assert graph["assigned_checks"] == graph["declared_links"] == 1
    assert graph["links"][0]["check_assigned"]
    data = call(cli, project, "verify", "t2", "--session", "s")
    assert data["verdict"] == "pass"
    assert data["feature_checks"]["link_checks"] == {"pass": 1}
    assert [e["check"] for e in data["evidence"]].count("feature receipt") == 1
    args = ("feature", "evidence", "t2")
    report = call(cli, project, *args)
    assert report["link_checks"] == [{"writer": "fare", "reader": "receipt", "data": "total", "result": "pass"}]
    call(cli, project, *assign, "--remove")
    assert call(cli, project, *args)["state"] == "stale"
    call(cli, project, *assign, "--test", test)
    call(cli, project, "feature", "update", "receipt", "--test", "false")
    graph = call(cli, project, "feature", "coverage", "--all")["graph"]
    assert graph["assigned_checks"] == 0 and graph["stale_checks"] == graph["unassigned"] == 1
    assert call(cli, project, *args)["state"] == "stale"


def test_link_check_failure_is_visible_and_cannot_inherit_a_status_label(cli, project):
    _verify_project(cli, project, example=True)
    test = "grep -qx old value.txt"
    add(cli, project, "producer", "--status", "verified", "--file", "value.txt", "--writes", "total")
    add(cli, project, "consumer", "--status", "verified", "--reads", "total", "--test", test)
    call(cli, project, "feature", "link", "producer", "consumer", "--data", "total", "--test", test)
    data = call(cli, project, "verify", "t2", "--session", "s")
    assert data["verdict"] == "fail"
    assert data["feature_checks"]["link_checks"] == {"fail": 1}
    assert call(cli, project, "feature", "show", "consumer")["feature"]["status"] == "verified"
    assert call(cli, project, "feature", "evidence", "t2")["state"] == "unverified"


def test_changed_reader_of_a_broad_write_cannot_reuse_a_previous_link_pass():
    graph = {"a": {"files": [], "reads": [], "writes": ["orders/*"], "status": "verified", "tests": []},
             "b": {"files": ["b.py"], "reads": ["orders/first"], "writes": [], "status": "shipped",
                   "tests": ["check-order"],
                   "link_checks": [{"writer": "a", "data": "orders/*", "command": "check-order"}]}}
    paths = ["b.py"]
    prior = feature_select.select(graph, paths)
    assert prior["link_checks"][0]["reads"] == ["orders/first"]
    graph["b"]["reads"] = ["orders/second"]
    later = feature_select.select(graph, paths)
    assert prior["tests"] == later["tests"]
    assert binding.snapshot(paths, {}, prior) != binding.snapshot(paths, {}, later)


def test_changed_assumption_or_examples_invalidate_a_bound_pass(cli, project, monkeypatch):
    _verify_project(cli, project, example=True)
    add(cli, project, "order", "--file", "value.txt", "--status", "verified", "--test", "test -e value.txt")
    assert call(cli, project, "verify", "t2", "--session", "s")["verdict"] == "pass"
    ctx = Context(project, PLUGIN)
    original = runs.load(ctx, "t2")
    strike = {"event": assume.STRUCK, "detail": {"text": "Old decision", "instead": "New policy"}}
    monkeypatch.setattr(runs, "load", lambda *_: {**original, "history": original["history"] + [strike]})
    assert feature_evidence.report(ctx, "t2")["reason"] == "struck_line"
    example = project / ".factory" / "tickets" / "t2" / "examples" / "accept-value.sh"
    example.write_text("exit 0\n")
    assert call(cli, project, "feature", "evidence", "t2")["state"] == "stale"
