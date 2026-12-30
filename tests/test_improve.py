"""The sstack spelling uses the installed kernel, including its guards and project state."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, git
from test_authority import UNATTENDED
from test_authority_grants import guard


def alias(project: Path, *args: str, stdin: str = ""):
    env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z"}
    for name in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID"):
        env.pop(name, None)
    process = subprocess.run([sys.executable, str(CLI.with_name("sstack")), "--project", str(project), *args],
                             cwd=project.parent, input=stdin, text=True, capture_output=True, env=env, timeout=20)
    return process.returncode, json.loads(process.stdout), process.stdout


def snapshot(project):
    return {p.relative_to(project): p.read_bytes() for p in (project / ".factory").rglob("*") if p.is_file()}


def test_alias_and_empty_report_leave_new_project_alone(cli, project):
    assert os.access(CLI.with_name("sstack"), os.X_OK)
    result = alias(project, "improve", "--session", "reader")
    assert result == cli(project, "improve")
    assert result[0] == 0 and result[1] == {
        "active_lesson_ids": [], "runs_examined": 0, "repeated_checks": [],
        "recommendations": [], "skill": "/factory:improve", "read_only": True,
    }
    assert alias(project, "next") == cli(project, "next")
    assert alias(project, "improve", "--apply") == cli(project, "improve", "--apply")
    assert alias(project, "improve", "--apply")[0] == 2
    assert not (project / ".factory").exists()


def test_alias_and_original_share_lesson_history(cli, project):
    append = ("intent", "append", "--type", "lesson", "--source", "event")
    assert alias(project, *append, stdin="private first lesson")[0] == 0
    assert cli(project, *append, "--supersedes", "I1", "--text", "private replacement")[0] == 0
    assert cli(project, "intent", "append", "--type", "note", "--source", "event", "--text", "private note")[0] == 0
    before = snapshot(project)
    result = alias(project, "improve")
    assert result == cli(project, "improve")
    assert result[1]["active_lesson_ids"] == ["I2"]
    assert "private" not in result[2]
    assert before == snapshot(project)


def test_distinct_failed_runs_only(cli, project, tmp_path):
    def ok(*args):
        code, data, _ = cli(project, *args)
        assert code == 0, data

    def fail(ticket, checks, attempts=1):
        path = tmp_path / "evidence.json"
        rows = [{"check": name, "result": "fail", "command": "private command", "detail": "private failure"}
                for name in checks + ["fail", "ERROR", "skipped", "private prose", "finding 1", "", None]]
        rows.extend([{"check": "lint", "result": "pass"}, {"check": "other", "result": "inconclusive"}])
        path.write_text(json.dumps(rows))
        ok("run", "create", ticket, "--branch", "feat/" + ticket, "--base-sha", git(project, "rev-parse", "HEAD"))
        ok("run", "claim", ticket, "--session", "writer")
        for phase in ("plan", "build"):
            ok("run", "advance", ticket, phase, "--session", "writer")
        for _ in range(attempts):
            ok("run", "advance", ticket, "verify", "--session", "writer")
            ok("run", "verdict", ticket, "--session", "writer", "--verdict", "fail", "--evidence-file", str(path))
        ok("run", "release", ticket, "--session", "writer")

    labels = ["test", "bug-repro", "feature receipts", "discriminate"]
    fail("c", labels + ["only-once", "test"], 2)
    assert alias(project, "improve")[1]["repeated_checks"] == []
    fail("a", labels)
    fail("b", ["test"])
    before = snapshot(project)
    code, data, raw = alias(project, "improve")
    assert code == 0 and data["runs_examined"] == 3
    assert data["repeated_checks"] == [
        {"check": "test", "tickets": ["a", "b", "c"], "run_count": 3},
        *[{"check": name, "tickets": ["a", "c"], "run_count": 2} for name in sorted(labels[1:])],
    ]
    assert [r["check"] for r in data["recommendations"]] == ["test", "bug-repro", "discriminate"]
    assert "private" not in raw
    brief = alias(project, "improve", "--brief")
    assert brief == cli(project, "improve", "--brief")
    assert brief[1]["repeated_check_count"] == 4
    assert brief[1]["recommendations"][0]["evidence"] == {
        "failed_tickets": 3, "later_pass": 0, "still_failing": 1, "unknown": 2,
        "pass_only": 0, "examples": ["c", "a"], "comparison": None, "cost": None,
    }
    assert "private" not in brief[2] and before == snapshot(project)


def test_alias_obeys_guard(cli, project):
    for name in ("factory", "sstack"):
        text = f"{name} assume t1 --session s1 <<'TEXT'\n- Never git push --force\nTEXT"
        assert guard(cli, project, text) is None
        assert guard(cli, project, text + "\ngit push --force origin topic")
        assert guard(cli, project, f"{name} autopilot unmark other", env=UNATTENDED)
        assert guard(cli, project, f"{name} land t1 --approve", env=UNATTENDED)


def test_brief_read_only_and_excludes_trial(cli, project):
    code, data, _ = alias(project, "improve", "--brief", "--session", "read")
    assert code == 0 and data == {
        "read_only": True, "skill": "/factory:improve", "runs_examined": 0,
        "repeated_check_count": 0, "active_lesson_count": 0, "recommendations": [],
    }
    assert alias(project, "improve", "--brief", "--trial")[0] == 2
    assert not (project / ".factory").exists()
    cli(project, "intent", "append", "--type", "lesson", "--source", "event", "--text", "private")
    assert alias(project, "improve", "--brief")[1]["active_lesson_count"] == 1


def _verdict(outcome, *checks):
    return {"event": "verdict", "detail": {
        "verdict": outcome, "evidence": [
            {"check": name, "result": result, "detail": "private diagnostic", "command": "private command"}
            for name, result in checks
        ],
    }}


def _digest(monkeypatch, records, brief=True):
    from factory_cli import improve

    monkeypatch.setattr(improve.runs, "list_runs", lambda _: records)
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    return improve.report(None, brief=brief)


def test_followup_uses_evidence_in_the_latest_attempt(monkeypatch):
    failed = _verdict("fail", ("test", "fail"))
    passed = _verdict("pass", ("test", "pass"))
    histories = {
        "fixed": [failed, passed],
        "failed-again": [failed, passed, failed],
        "one-try": [failed],
        "omitted": [failed, _verdict("pass", ("other", "pass"))],
        "conflict": [failed, _verdict("pass", ("test", "pass"), ("test", "skipped"))],
        "rerun": [failed, passed, {"event": "rerun", "detail": {"verdict": "flaky"}}],
        "other-red": [failed, _verdict("fail", ("test", "pass"), ("lint", "fail"))],
        "invalid": [failed, {"event": "verdict", "detail": {"verdict": "pass", "evidence": [None, 2]}}],
        "control": [passed],
        "another": [passed],
        "bad-control": [_verdict("fail", ("test", "pass"))],
    }
    records = [{"ticket": ticket, "history": history} for ticket, history in histories.items()]
    data = _digest(monkeypatch, records)
    assert data["runs_examined"] == 11 and data["repeated_check_count"] == 1
    evidence = data["recommendations"][0]["evidence"]
    assert evidence == {
        "failed_tickets": 8, "later_pass": 2, "still_failing": 1, "unknown": 5,
        "pass_only": 2, "examples": ["failed-again", "fixed"], "comparison": "another", "cost": None,
    }
    assert "private" not in json.dumps(data)
    assert _digest(monkeypatch, list(reversed(records))) == data
    assert _digest(monkeypatch, records, brief=False)["recommendations"] == data["recommendations"]


def test_brief_prioritises_open_cases_and_bounds_output(monkeypatch):
    labels = [(f"check-{i}", "fail") for i in range(15)]
    labels.extend([(None, []), (["private"], "fail"), ("secret data", "fail"), ("x" * 5000, "fail")])
    failed = _verdict("fail", *labels)
    recovered = _verdict("pass", *((f"check-{i}", "pass") for i in range(15)))
    runs = [{"ticket": f"fixed-{i}", "history": [failed, recovered]} for i in range(100)]
    runs += [{"ticket": f"item-{i}", "history": [_verdict("fail", ("open", "fail"))]} for i in range(2)]
    data = _digest(monkeypatch, runs)
    assert len(data["recommendations"]) == 3
    lead = data["recommendations"][0]
    assert lead["check"] == "open" and lead["evidence"]["comparison"] is None
    assert data["recommendations"][1]["evidence"]["later_pass"] == 100
    assert data["repeated_check_count"] == 16
    assert len(json.dumps(data)) < 3000
    assert "secret" not in json.dumps(data) and "private" not in json.dumps(data)


def test_no_retry_or_duplicate_run_creates_a_second_ticket(monkeypatch):
    fail = _verdict("fail", ("test", "fail"), ("test", "fail"))
    duplicate = {"ticket": "one", "history": [fail, fail]}
    assert _digest(monkeypatch, [duplicate, duplicate])["recommendations"] == []


def test_invalid_run_remains_a_visible_error(monkeypatch):
    from factory_cli.common import FactoryError

    for record in (None, {"ticket": "private data"}, {"ticket": "valid", "history": "private data"}):
        with pytest.raises(FactoryError) as err:
            _digest(monkeypatch, [record])
        assert err.value.code == "corrupt_json" and "private" not in err.value.message


def _commands(outcome, *commands):
    event = _verdict(outcome, *(("test", outcome) for _ in commands))
    for row, command in zip(event["detail"]["evidence"], commands):
        row["command"] = command
    return event


def test_followup_must_retest_the_failed_commands_under_a_shared_label(monkeypatch):
    from factory_cli import improve

    users, wallet = "pytest tests/users.py", "pytest tests/wallet.py"
    failed = _commands("fail", users)
    passed = _commands("pass", users)
    unnamed = _commands("fail", "")
    del unnamed["detail"]["evidence"][0]["command"]
    cases = {
        "changed": ("unknown", [failed, _commands("pass", wallet)]),
        "another-failure": ("unknown", [failed, _commands("fail", wallet)]),
        "missing": ("unknown", [failed, _commands("pass", "")]),
        "added": ("unknown", [unnamed, passed]),
        "omitted": ("unknown", [_commands("fail", users, wallet), passed]),
        "incomplete": ("unknown", [failed, _commands("fail", wallet), passed]),
        "same": ("later_pass", [failed, passed]),
        "unnamed": ("later_pass", [unnamed, _commands("pass", "")]),
        "covered": ("later_pass", [_commands("fail", users, wallet), _commands("pass", wallet, users)]),
        "repeat": ("still_failing", [failed, _commands("fail", wallet, users)]),
    }
    records = []
    for ticket, (expected, history) in cases.items():
        record = {"ticket": ticket, "history": history}
        assert improve._outcomes(record) == {"test": expected}, ticket
        records.append(record)
    for brief in (True, False):
        data = _digest(monkeypatch, records, brief=brief)
        evidence = data["recommendations"][0]["evidence"]
        assert (evidence["later_pass"], evidence["still_failing"], evidence["unknown"]) == (3, 1, 6)
        assert "pytest" not in json.dumps(data) and "private" not in json.dumps(data)


def test_malformed_commands_cannot_match_or_appear_in_a_digest(monkeypatch):
    records = []
    for i, command in enumerate((None, [], {"private": 1}, False, "  ", "private\x00", "\ud800")):
        failed = _commands("fail", command)
        passed = _commands("pass", command)
        for j, history in enumerate(([failed, passed], [failed, failed], [passed])):
            records.append({"ticket": f"ticket-{i}-{j}", "history": history})
    for brief in (True, False):
        data = _digest(monkeypatch, records, brief=brief)
        evidence = data["recommendations"][0]["evidence"]
        assert evidence["unknown"] == evidence["failed_tickets"] == 14
        assert evidence["pass_only"] == 0
        assert "private" not in json.dumps(data) and "\\ud800" not in json.dumps(data)
