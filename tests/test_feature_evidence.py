"""Current behavior is a claim about selected commands on a particular patch."""

from __future__ import annotations

import json

import pytest

from conftest import PLUGIN, git
from factory_cli import assume, binding, feature_evidence, feature_select, improve, runs
from factory_cli.common import Context, FactoryError
from test_features import _verify_project, add
from test_improve import _verdict
from test_sstack_startup import launch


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
    first = call(cli, project, *args)
    assert first["state"] == "unverified" and "inspect" not in first
    data = call(cli, project, "verify", "t2", "--session", "s")
    assert data["verdict"] == "pass", data
    assert data["feature_checks"]["counts"] == {"pass": 2, "skipped": 1}
    report = call(cli, project, *args)
    assert report["state"] == "current" and "grep" not in json.dumps(report), report
    assert report["checks"] == {"fare": "pass", "receipt": "skipped", "export": "pass"}
    assert "run show TICKET --check 'feature ID'" in report["inspect"]
    assert "ID marked pass" in report["inspect"]
    via_sstack = launch(project, *args, CLAUDE_PROJECT_DIR="")
    assert via_sstack.returncode == 0
    assert "factory run show" in report["inspect"]
    assert "sstack run show" in json.loads(via_sstack.stdout)["inspect"]
    latest = call(cli, project, "run", "show", "t2", "--check", "feature fare")["events"][-1]
    assert {(r["command"], r["result"]) for r in latest["results"]} == {
        ("test -s value.txt", "pass"), ("grep -qx new value.txt", "pass"),
    }
    assert report["reasons"]["export"]["via"] == "receipt"
    assert report["coverage_gaps"]["without_tests"] == ["receipt"]
    (project / "value.txt").write_text("wrong\n")
    changed = call(cli, project, *args)
    assert changed["state"] == "stale" and changed["checks"] == {} and "inspect" not in changed
    (project / "value.txt").write_text("new\n")
    assert call(cli, project, *args)["state"] == "current"
    call(cli, project, "feature", "update", "export", "--test", "touch unauthorized")
    assert call(cli, project, *args)["state"] == "stale"
    assert not (project / "unauthorized").exists()


def test_dropped_owner_still_checks_the_change_with_current_commands(cli, project):
    legacy = project / "prices.txt"
    legacy.write_text("old\n")
    add(cli, project, "quote", "--status", "shipped", "--file", "./prices.txt", "--writes", "total",
        "--test", "touch retired")
    add(cli, project, "stock", "--status", "shipped", "--file", "prices.txt", "--test", "true")
    add(cli, project, "print", "--status", "shipped", "--reads", "total", "--test", "true")
    git(project, "add", "-f", ".factory/features.json")
    _verify_project(cli, project, example=True)
    legacy.unlink()
    call(cli, project, "feature", "update", "quote", "--file", "source.txt",
         "--test", "test -e prices.txt || test -s replacement.txt")
    changed = call(cli, project, "feature", "affected", "--base", "HEAD")
    assert changed["selected"] == ["print", "quote", "stock"]
    assert changed["reasons"]["quote"] == {"kind": "base_file", "path": "prices.txt"}
    assert changed["reasons"]["print"]["via"] == "quote"
    assert call(cli, project, "feature", "affected", "--file", "prices.txt")["selected"] == ["stock"]
    verify = ("verify", "t2", "--session", "s")
    assert call(cli, project, *verify)["verdict"] == "fail"
    assert call(cli, project, "feature", "evidence", "t2")["last_failed"] == ["quote"]
    (project / "replacement.txt").write_text("new\n")
    assert call(cli, project, *verify)["verdict"] == "pass"
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["checks"] == {"print": "pass", "quote": "pass", "stock": "pass"}
    assert report["reasons"] == changed["reasons"]
    call(cli, project, "feature", "update", "quote", "--test", "false")
    assert call(cli, project, "feature", "evidence", "t2")["state"] == "stale"
    assert not (project / "retired").exists()


def test_retired_glob_only_selects_paths_that_existed_in_the_nested_project(cli, project):
    root = project / "pkg"
    root.mkdir()
    (root / "old.txt").write_text("before")
    add(cli, root, "rate", "--file", "*.txt", "--status", "verified", "--test", "true")
    git(project, "add", "-f", "pkg")
    git(project, "commit", "-qm", "track project")
    call(cli, root, "feature", "update", "rate", "--file", "current.py")
    (root / "new.txt").write_text("new")
    assert call(cli, root, "feature", "affected")["selected"] == []
    (root / "old.txt").write_text("after")
    changed = call(cli, root, "feature", "affected")
    assert changed["selected"] == ["rate"]
    assert changed["reasons"]["rate"]["path"] == "old.txt"
    assert changed["unmatched"] == ["new.txt", "old.txt"]


def test_unavailable_comparison_invalidates_a_pass_and_allows_reverification(cli, project):
    add(cli, project, "rate", "--file", "README.md", "--status", "shipped", "--test", "true")
    ctx = Context(project, PLUGIN)
    checks = binding.check_inputs(ctx, ["README.md"])
    checks["feature_base"] = "b" * 40
    with pytest.raises(FactoryError) as error:
        binding.require_inputs(ctx, "rate", checks)
    assert error.value.code == "unbound_verdict"


def test_replay_distinguishes_a_missing_comparison_from_unreadable_history(cli, project, monkeypatch):
    add(cli, project, "rate", "--file", "README.md", "--status", "shipped", "--test", "true")
    ctx = Context(project, PLUGIN)
    original = git(project, "rev-parse", "HEAD")
    git(project, "commit", "-qm", "advance the comparison", "--allow-empty")
    comparison = git(project, "rev-parse", "HEAD")
    checks = binding.check_inputs(ctx, ["README.md"], comparison)

    def unreadable(*args):
        raise FactoryError("git_failed", "private map read error")

    monkeypatch.setattr(feature_select, "_prior_owners", unreadable)

    def refusal(base, run_base, branch=None):
        with pytest.raises(FactoryError) as error:
            replay = {"base_sha": run_base, "branch": branch}
            binding.require_inputs(ctx, "rate", {**checks, "feature_base": base}, replay=replay)
        assert "private" not in error.value.message
        return error.value.code

    assert refusal(comparison, original) == "git_failed"
    assert refusal("b" * 40, original) == "unbound_verdict"
    assert refusal("b" * 40, "a" * 40) == "git_failed"
    assert refusal("b" * 40, original, "missing-branch") == "git_failed"

    shallow = project.parent / "shallow"
    shallow.write_text(comparison + "\n")
    monkeypatch.setenv("GIT_SHALLOW_FILE", str(shallow))
    assert refusal("b" * 40, original) == "git_failed"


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
    assert feature_evidence._results(selection, [row, {**row, "command": "y", "result": "skipped"}]) == {"a": "unknown"}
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


def test_skipped_reader_does_not_prove_a_link_and_can_be_checked_again(cli, project):
    _verify_project(cli, project, example=True)
    (project / "check_board.py").write_text(
        "import unittest\n"
        "from pathlib import Path\n"
        "class Board(unittest.TestCase):\n"
        "    @unittest.skipUnless(Path('screen.ready').exists(), 'screen unavailable')\n"
        "    def test_screen(self):\n"
        "        self.assertEqual(Path('value.txt').read_text().strip(), 'new')\n"
    )
    command = "python3 -m unittest check_board.Board.test_screen"
    add(cli, project, "status", "--status", "shipped", "--file", "value.txt", "--writes", "state")
    add(cli, project, "screen", "--status", "verified", "--reads", "state", "--test", command)
    call(cli, project, "feature", "link", "status", "screen", "--data", "state", "--test", command)
    for expected in ("skipped", "pass"):
        if expected == "pass":
            (project / "screen.ready").touch()
        verified = call(cli, project, "verify", "t2", "--session", "s")
        assert verified["verdict"] == "pass"
        assert verified["feature_checks"]["link_checks"] == {expected: 1}
        report = call(cli, project, "feature", "evidence", "t2")
        assert report["state"] == "current"
        assert report["checks"]["screen"] == report["link_checks"][0]["result"] == expected
        assert ("inspect" in report) == (expected == "pass")


@pytest.mark.parametrize("assignment,preserve", [
    (None, True), ("skipped", False), ("skipped", True), ("pass", True),
])
def test_preservation_brief_counts_only_skipped_link_assignments(cli, project, assignment, preserve):
    empty = "python3 -m unittest discover -p test_display.py"
    active = "test -s README.md"
    call(cli, project, "setup", "--portable", "--commit")
    add(cli, project, "source", "--status", "shipped", "--file", "README.md", "--writes", "text")
    add(cli, project, "display", "--status", "verified", "--reads", "text", "--test", empty, "--test", active)
    if assignment:
        call(cli, project, "feature", "link", "source", "display", "--data", "text",
             "--test", empty if assignment == "skipped" else active)
    git(project, "add", ".factory/features.json")
    git(project, "commit", "-qm", "map the display")
    call(cli, project, "begin", "t2", "--session", "s", "--ask", "Reword the opening.", "--lane", "fast")
    (project / "README.md").write_text("updated text\n")
    flags = ["--same-behaviour"] if preserve else []
    result = call(cli, project, "verify", "t2", "--session", "s", *flags)
    assert result["verdict"] == "pass"
    assert result["feature_checks"]["link_checks"] == ({assignment: 1} if assignment else {})
    brief = result["brief"]
    assert empty not in brief and active not in brief
    if preserve and assignment == "skipped":
        assert "1 assigned link check skipped" in brief and "factory feature evidence t2" in brief
    else:
        assert "feature evidence" not in brief


def test_zero_tests_cannot_count_as_a_pass_even_if_the_detail_was_clipped(project, monkeypatch):
    from factory_cli import verify_shell

    def run(*args):
        return {"result": "pass", "output": "Ran 0 tests in 0.000s\n\nOK\n", "detail": "OK"}

    monkeypatch.setattr(verify_shell, "run_shell", run)
    chosen = {"tests": [{"feature": "screen", "command": "check"}], "skipped": []}
    (row,) = feature_select.verify_evidence(Context(project, PLUGIN), None, 5, chosen)
    assert row["result"] == "skipped" and "no test ran" in row["detail"]


def test_current_evidence_keeps_a_reader_failure_on_both_trees(cli, project):
    _verify_project(cli, project, example=True)
    command = "grep -qx utf8 value.txt"
    add(cli, project, "beacon", "--status", "shipped", "--file", "value.txt", "--writes", "frame",
        "--test", "test -s value.txt")
    add(cli, project, "radio", "--status", "verified", "--reads", "frame", "--test", command)
    call(cli, project, "feature", "link", "beacon", "radio", "--data", "frame", "--test", command)
    verified = call(cli, project, "verify", "t2", "--session", "s")
    assert verified["verdict"] == "pass"
    assert verified["feature_checks"]["counts"] == {"pass": 1, "inconclusive": 1}
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["state"] == "current"
    assert report["checks"] == {"beacon": "pass", "radio": "inconclusive"}
    assert report["link_checks"][0]["result"] == "inconclusive"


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


def test_disconnected_check_stays_visible_without_running_the_old_reader(cli, project):
    _verify_project(cli, project, example=True)
    add(cli, project, "fare", "--status", "shipped", "--file", "value.txt", "--writes", "total")
    add(cli, project, "bill", "--status", "verified", "--reads", "total", "--test", "false")
    call(cli, project, "feature", "link", "fare", "bill", "--data", "total", "--test", "false")
    call(cli, project, "feature", "update", "fare", "--writes", "subtotal")
    affected = call(cli, project, "feature", "affected", "--file", "value.txt")
    gaps = [{"writer": "fare", "reader": "bill", "data": "total"}]
    assert affected["coverage_gaps"]["disconnected_checks"] == gaps
    assert "bill" not in affected["reasons"] and "false" not in str(affected["tests"])
    assert call(cli, project, "verify", "t2", "--session", "s")["verdict"] == "pass"
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["coverage_gaps"]["disconnected_checks"] == gaps and not report["link_checks"]
    assert "bill" not in report["checks"]


def test_direct_data_change_only_warns_for_its_old_reader(cli, project):
    add(cli, project, "catalog", "--writes", "rates.csv", "--writes", "tax.csv")
    for reader, name in (("price", "rates.csv"), ("charge", "tax.csv")):
        add(cli, project, reader, "--reads", name, "--test", "check-" + reader)
        call(cli, project, "feature", "link", "catalog", reader, "--data", name, "--test", "check-" + reader)
        call(cli, project, "feature", "update", reader, "--reads", "other.csv")
    result = call(cli, project, "feature", "affected", "--file", "rates.csv")
    assert result["coverage_gaps"]["disconnected_checks"] == [
        {"writer": "catalog", "reader": "price", "data": "rates.csv"}]
    assert set(result["reasons"]) == {"catalog"}


@pytest.mark.parametrize("catalog_edit", [False, True])
def test_next_ticket_checks_a_committed_move_with_current_commands(cli, project, catalog_edit):
    (project / "rates.txt").write_text("north 4\n")
    add(cli, project, "fares", "--file", "./rates.txt", "--writes", "price", "--status", "shipped",
        "--test", "touch retired")
    add(cli, project, "receipt", "--reads", "price", "--status", "verified", "--test", "true")
    git(project, "add", "-f", "rates.txt", ".factory/features.json")
    git(project, "commit", "-qm", "declare fares before the move")
    git(project, "mv", "rates.txt", "table.txt")
    if catalog_edit:
        git(project, "commit", "-qm", "move rates")
        add(cli, project, "separate", "--file", "other.txt", "--test", "false", "--status", "verified")
        git(project, "add", "-f", ".factory/features.json")
    _verify_project(cli, project, example=True)
    command = "grep -qx 'north 4' table.txt"
    call(cli, project, "feature", "update", "fares", "--test", command)
    before = (project / ".factory/features.json").read_bytes()
    (project / "table.txt").write_text("north 5\neast 8\n")
    changed = call(cli, project, "feature", "affected")
    assert changed["selected"] == ["fares", "receipt"]
    assert changed["reasons"]["fares"] == {"kind": "base_move", "from": "rates.txt", "path": "table.txt"}
    assert changed["reasons"]["receipt"]["via"] == "fares"
    assert "table.txt" in changed["unmatched"] and "moves" not in changed
    assert call(cli, project, "feature", "affected", "--file", "table.txt")["selected"] == []
    verify = ("verify", "t2", "--session", "s")
    assert call(cli, project, *verify)["verdict"] == "fail"
    assert call(cli, project, "feature", "evidence", "t2")["last_failed"] == ["fares"]
    (project / "table.txt").write_text("north 4\neast 8\n")
    assert call(cli, project, *verify)["verdict"] == "pass"
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["state"] == "current" and report["checks"] == {"fares": "pass", "receipt": "pass"}
    assert report["reasons"] == changed["reasons"]
    assert (project / ".factory/features.json").read_bytes() == before
    assert not (project / "retired").exists()
    call(cli, project, "feature", "update", "fares", "--test", "false")
    assert call(cli, project, "feature", "evidence", "t2")["state"] == "stale"


def test_lost_readers_follow_the_prior_data_path_without_running_old_commands(cli, project):
    add(cli, project, "fare", "--file", "value.txt", "--writes", "price")
    add(cli, project, "invoice", "--reads", "price", "--writes", "lines")
    add(cli, project, "receipt", "--reads", "lines", "--status", "verified", "--test", "touch retired")
    add(cli, project, "book", "--reads", "price", "--status", "shipped", "--test", "false")
    call(cli, project, "feature", "link", "fare", "book", "--data", "price", "--test", "false")
    add(cli, project, "other", "--reads", "unrelated", "--status", "verified", "--test", "false")
    git(project, "add", "-f", ".factory/features.json")
    _verify_project(cli, project, example=True)
    call(cli, project, "feature", "update", "receipt", "--test", "touch current")
    call(cli, project, "feature", "update", "fare", "--writes", "new-price")
    preview = call(cli, project, "feature", "affected", "--base", "HEAD")
    gaps = preview["coverage_gaps"]
    assert gaps["lost_readers"] == ["receipt"]
    assert gaps["disconnected_checks"] == [{"writer": "fare", "reader": "book", "data": "price"}]
    assert not preview["tests"] and "touch retired" not in str(preview) and "touch current" not in str(preview)
    assert "lost_readers" not in call(cli, project, "feature", "affected", "--file", "value.txt")["coverage_gaps"]
    assert call(cli, project, "verify", "t2", "--session", "s")["verdict"] == "pass"
    report = call(cli, project, "feature", "evidence", "t2")
    assert report["state"] == "current" and report["coverage_gaps"] == gaps
    assert "receipt" not in report["checks"]
    assert not (project / "retired").exists() and not (project / "current").exists()


def test_another_route_to_the_same_reader_does_not_report_a_loss(cli, project):
    add(cli, project, "price", "--file", "README.md", "--writes", "rate", "--writes", "tax")
    add(cli, project, "receipt", "--reads", "rate", "--reads", "tax", "--status", "verified", "--test", "true")
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "record both routes")
    (project / "README.md").write_text("new")
    call(cli, project, "feature", "update", "receipt", "--reads", "tax")
    preview = call(cli, project, "feature", "affected")
    assert preview["selected"] == ["receipt"]
    assert "lost_readers" not in preview["coverage_gaps"]


def test_a_changed_data_file_can_lose_its_only_consumer(cli, project):
    (project / "orders.csv").write_text("first")
    add(cli, project, "count", "--reads", "orders.csv", "--status", "verified", "--test", "false")
    git(project, "add", "-f", ".factory/features.json", "orders.csv")
    git(project, "commit", "-qm", "record data file")
    (project / "orders.csv").write_text("second")
    call(cli, project, "feature", "update", "count", "--reads", "archive.csv")
    preview = call(cli, project, "feature", "affected")
    assert preview["coverage_gaps"]["lost_readers"] == ["count"]
    assert preview["unmatched"] == ["orders.csv"] and not preview["selected"]


def test_retired_features_and_malformed_history_cannot_revive_a_dependency():
    graph = {
        "source": {"files": ["source.py"], "reads": [], "writes": ["total"], "tests": [], "status": "pending"},
        "copy": {"files": [], "reads": ["bill"], "writes": [], "tests": ["false"], "status": "verified"},
    }
    paths = ["source.py"]
    result = feature_select.select(graph, paths)
    old = {**graph, "retired": {"reads": ["total"], "writes": ["bill"]}}
    assert feature_select._lost_readers(old, graph, paths, result, {}) == []
    for invalid in (None, [False], "total", {"total": 1}):
        before = {**graph, "copy": {"reads": invalid}}
        assert feature_select._lost_readers(before, graph, paths, result, {}) == []


def test_omitted_test_list_on_a_lost_reader_is_not_a_runnable_check():
    history = {"view": {"reads": ["events.csv"], "writes": []}}
    current = {"view": {"reads": ["other.csv"], "writes": [], "status": "verified"}}
    paths = ["events.csv"]
    selected = feature_select.select(current, paths)
    assert feature_select._lost_readers(history, current, paths, selected, {}) == []


@pytest.mark.parametrize("change", ["mistake", "intentional", "command"])
def test_stale_pass_names_only_previously_checked_readers_off_the_current_route(cli, project, change):
    call(cli, project, "setup", "--portable", "--commit")
    add(cli, project, "source", "--file", "README.md", "--writes", "title")
    add(cli, project, "relay", "--reads", "title", "--writes", "label")
    test = "grep -qx revised README.md"
    add(cli, project, "board", "--status", "shipped", "--reads", "label", "--test", test)
    add(cli, project, "index", "--status", "verified", "--reads", "title", "--test", test)
    call(cli, project, "feature", "link", "source", "index", "--data", "title", "--test", test)
    add(cli, project, "absent", "--status", "verified", "--reads", "title", "--test", "false")
    git(project, "add", ".factory/features.json")
    git(project, "commit", "-qm", "record display routes")
    call(cli, project, "begin", "title", "--session", "s", "--ask", "Revise the heading.", "--lane", "fast")
    call(cli, project, "feature", "update", "absent", "--reads", "archive")
    (project / "README.md").write_text("revised\n")
    git(project, "commit", "-qm", "revise title", "README.md")
    verify = ("verify", "title", "--session", "s")
    assert call(cli, project, *verify)["verdict"] == "pass"
    if change != "command":
        call(cli, project, "feature", "update", "source", "--writes", "other")
    else:
        call(cli, project, "feature", "update", "board", "--test", "test -s README.md")
    code, result, _ = cli(project, "seal", "title", "--session", "s")
    assert code == 1 and result["error"]["code"] == "unbound_verdict", result
    message = result["error"]["message"]
    reason = call(cli, project, "next", "--ticket", "title", "--session", "s")["reason"]
    stale = call(cli, project, "feature", "evidence", "title")
    assert stale["state"] == "stale" and stale["reason"] == "unbound_verdict" and not stale["checks"]
    if change == "command":
        assert "coverage_gaps" not in stale
    else:
        assert stale["coverage_gaps"] == {"lost_readers": ["board", "index"]}
        assert test not in str(stale)
    retry_command = "factory verify title --session s"
    assert reason.endswith(retry_command) and reason.count("factory verify") == 1
    if change != "command":
        assert "board, index" in reason and "absent" not in reason and test not in reason
        assert reason.index("unintended reroute") < reason.index(retry_command)
        assert "board, index" in message and "absent" not in message and test not in message
        assert message.index("unintended reroute") < message.index("factory verify title")
        assert "--session" in message
        if change == "mistake":
            call(cli, project, "feature", "update", "source", "--writes", "title")
        else:
            retry = call(cli, project, *verify)
            assert retry["verdict"] == "pass"
            assert [r["check"] for r in retry["evidence"] if r["check"].startswith("feature ")] == ["feature source"]
        assert call(cli, project, "seal", "title", "--session", "s")["sealed"]
    else:
        assert reason.endswith("next: " + retry_command)
        assert message == ("the pass for 'title' does not cover the current project or feature checks. "
                           "Run factory verify title again")


def test_stale_pass_ignores_unrelated_results_before_tracing_readers(monkeypatch):
    detail = {"kernel_checks": True, "binding": {"checks": {"paths": ["a.py"]}}, "verdict": "pass",
              "evidence": [{"check": "lint", "result": "pass", "command": "check"}]}
    replay = {"history": [{"event": "verdict", "detail": detail}]}
    monkeypatch.setattr(feature_select, "_lost_readers", lambda *_: pytest.fail("no reader evidence"))
    assert not binding._dropped_readers(replay, detail["binding"]["checks"], {}, {}, {})


def test_blank_check_cannot_supply_a_reader_warning():
    base = {"view": {"reads": ["sales.csv"], "writes": []}}
    current = {"view": {"reads": ["other.csv"], "writes": [], "status": "verified", "tests": [" "]}}
    paths = ["sales.csv"]
    assert not feature_select._lost_readers(base, current, paths, feature_select.select(current, paths), {})


def test_only_a_current_unique_kernel_pass_can_show_a_lost_feature():
    row = {"check": "feature receipt", "command": "run print", "result": "pass"}
    bound = {"checks": {"digest": "bound"}, "skipped": []}
    passed = {"kernel_checks": True, "verdict": "pass", "binding": bound, "evidence": [row]}
    event = {"event": "verdict", "detail": passed}
    record = {"history": [event, {"event": "claimed"}]}
    assert feature_evidence.passed_commands(record, None) == {("feature receipt", "run print")}
    assert not feature_evidence.passed_commands(record, "changed")
    frozen = {"event": "verdict", "detail": {**passed, "binding": {**bound, "lock": "original"}}}
    assert not feature_evidence.passed_commands({"history": [frozen]}, None)
    for later in [
        {"event": "advanced", "phase": "verify"},
        {"event": "rerun", "detail": {"verdict": "fail"}},
        {"event": "verdict", "detail": {**passed, "verdict": "fail"}},
        {"event": "verdict", "detail": {**passed, "kernel_checks": False}},
        {"event": "verdict", "detail": {**passed, "binding": {**bound, "skipped": ["unreadable"]}}},
        {"event": "verdict", "detail": {**passed, "binding": {}}},
        {"event": "verdict", "detail": {**passed, "evidence": [row, row]}},
        {"event": "verdict", "detail": {**passed, "evidence": [{**row, "result": "skipped"}]}},
        {"event": "verdict", "detail": {**passed, "evidence": [{**row, "check": "tests"}]}},
    ]:
        assert not feature_evidence.passed_commands({"history": [event, later]}, None)
