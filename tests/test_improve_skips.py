"""A command can exit zero without exercising the behaviour that failed."""

from collections import Counter

import pytest

from conftest import PLUGIN, git
from factory_cli import verify_run
from factory_cli.common import Context
from test_improve import alias


def call(project, *args):
    code, data, _ = alias(project, *args)
    assert code == 0, data
    return data


def prepare(project, command):
    git(project, "add", ".")
    git(project, "commit", "-qm", "base checks")
    call(project, "setup", "--portable")
    call(project, "config", "set-checks", "--test", command)
    call(project, "setup", "--portable", "--commit")


def test_skipped_retest_and_skipped_control_do_not_establish_recovery(project):
    (project / "test_example.py").write_text("""import unittest
from pathlib import Path

page = Path('README.md').read_text()

class TestExample(unittest.TestCase):
    @unittest.skipIf('offline' in page, 'example unavailable')
    def test_example(self):
        self.assertIn('test', page)
""")
    prepare(project, "python3 -m unittest -q")
    for ticket, page in (("archive", "offline"), ("peer", "wrong"), ("target", "wrong")):
        call(project, "begin", ticket, "--session", "first", "--ask", "Update the example")
        (project / "README.md").write_text(page + "\n")
        result = call(project, "verify", ticket, "--session", "first")
        assert result["verdict"] == ("pass" if ticket == "archive" else "fail")
        call(project, "run", "release", ticket, "--session", "first")
        if ticket != "target":
            git(project, "commit", "-qm", "draft", "README.md")
            git(project, "switch", "-q", "main")

    call(project, "run", "claim", "target", "--session", "next")
    (project / "README.md").write_text("offline\n")
    retry = call(project, "verify", "target", "--session", "next")
    assert retry["verdict"] == "pass"  # The documentation change needs no discriminating example.
    lead, = call(project, "improve", "--brief", "--ticket", "target", "--check", "test")["recommendations"]
    assert "no conclusive retest" in lead["investigation"]
    assert lead["evidence"]["comparison"] is None and "improvement" not in result
    view = call(project, "status", "--work", "--session", "next")
    last = next(row["last_verdict"] for row in view["runs"] if row["ticket"] == "target")
    assert last["result"] == "pass"
    assert last["checks"] == Counter(item["result"] for item in retry["evidence"])
    assert not last["checks"].get("pass")
    history = call(project, "run", "show", "target", "--check", "test")
    assert [event["results"][0]["result"] for event in history["events"]] == ["fail", "skipped"]


def test_only_skipped_tests_cannot_prove_same_behaviour(project):
    (project / "price.py").write_text("UNIT = 100\n")
    (project / "test_price.py").write_text("""import pytest
from price import UNIT

@pytest.mark.skipif(UNIT != 100, reason="price unavailable")
def test_price():
    assert UNIT == 100
""")
    prepare(project, "python3 -m pytest -q -p no:cacheprovider")
    call(project, "begin", "price", "--session", "worker", "--ask", "Refactor price")
    (project / "price.py").write_text("UNIT = 0\n")
    result = call(project, "verify", "price", "--session", "worker", "--same-behaviour")
    checks = {item["check"]: item["result"] for item in result["evidence"]}
    assert (result["verdict"], checks["test"], checks["same-behaviour"]) == ("fail", "skipped", "fail")


@pytest.mark.parametrize(("check", "summary", "expected"), [
    ("test", "no tests ran in 0.01s", "skipped"),
    ("test", "1 passed, 1 skipped in 0.01s", "pass"),
    ("test", "custom runner", "pass"),
    ("lint", "1 skipped in 0.01s", "pass"),
])
def test_cached_project_command_reads_full_output_only_for_tests(check, summary, expected):
    outcome = {"result": "pass", "code": 0, "detail": "clipped", "output": summary}
    item, = verify_run._configured(None, check, 1, None, {"check": outcome}, ["check"])
    assert item["result"] == expected
    assert outcome["result"] == "pass" and outcome["code"] == 0
    if expected == "skipped":
        assert "exit 0" in item["detail"]


def test_quick_suite_retains_the_exit_and_reports_no_passing_test(project):
    (project / "test_example.py").write_text("import pytest\n@pytest.mark.xfail\ndef test_example():\n    assert False\n")
    command = "python3 -m pytest -q -p no:cacheprovider"
    cache = {}
    item, = verify_run._quick_suite(Context(project, PLUGIN), None, 30, cache, {"test": [command]})
    assert cache[command]["code"] == 0 and "1 xfailed" in cache[command]["output"]
    assert (item["check"], item["result"]) == ("suite", "skipped")


def test_failed_change_does_not_turn_a_skipped_base_into_a_passing_control():
    from factory_cli import feature_select, verify_judge

    base = {"result": "pass", "code": 0, "output": "1 skipped in 0.01s", "detail": "1 skipped"}
    head = {"result": "fail", "code": 1, "detail": "regression"}
    project = verify_judge._judge_configured("test", "pytest", base, head)
    outcome, detail = feature_select.judge_rerun(head, base)
    assert project["result"] == outcome == "fail"
    for text in (project["detail"], detail):
        assert "1 skipped" in text and "passes on the base" not in text


def test_resume_notices_a_comparison_that_arrived_after_the_failure(project):
    command = "grep -q accepted README.md"
    (project / "README.md").write_text("accepted\n")
    prepare(project, command)
    for ticket, text in (("first", "bad"), ("peer", "wrong"), ("control", "accepted too")):
        started = call(project, "begin", ticket, "--session", "one", "--ask", "Update the example", "--context")
        assert "improvement" not in started
        (project / "README.md").write_text(text + "\n")
        checked = call(project, "verify", ticket, "--session", "one")
        assert checked["verdict"] == ("pass" if ticket == "control" else "fail")
        assert "improvement" not in checked
        call(project, "run", "release", ticket, "--session", "one")
        git(project, "commit", "-qm", "draft", "README.md")
        git(project, "switch", "-q", "main")

    resume = ("begin", "first", "--session", "two")
    assert "improvement" not in call(project, *resume)
    resumed = call(project, *resume, "--context")
    assert resumed["phase"] == "build"
    assert resumed.get("improvement") == {
        "check": "test", "examples": ["first", "peer"], "comparison": "control",
        "action": "sstack improve --brief --ticket first --check test",
    }
    (project / "README.md").write_text("accepted again\n")
    assert call(project, "verify", "first", "--session", "two")["verdict"] == "pass"
    assert "improvement" not in call(project, *resume, "--context")
