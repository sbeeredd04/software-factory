"""factory regress (T1, local mode) and the regression leg of factory verify."""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git, lock_examples


def shipped(cli, project: Path, ticket: str, body: str, phase: str | None = "done") -> Path:
    folder = project / ".factory" / "tickets" / ticket / "examples"
    folder.mkdir(parents=True)
    (folder / "accept-case.sh").write_text(body, encoding="utf-8")
    (folder / "NO_REJECT.md").write_text("No input to refuse.\n", encoding="utf-8")
    lock_examples(project, ticket)
    if phase is not None:
        runs = project / ".factory" / "runs"
        runs.mkdir(parents=True, exist_ok=True)
        record = {"schema": 1, "ticket": ticket, "phase": phase, "history": []}
        (runs / f"{ticket}.json").write_text(json.dumps(record), encoding="utf-8")
    return folder


def test_exclude_leaves_a_ticket_out(cli, project):
    shipped(cli, project, "a", "exit 1\n")
    shipped(cli, project, "b", "exit 0\n")
    code, data, _ = cli(project, "regress", "--exclude", "a")
    assert (code, data["active"], data["cases"]) == (0, ["b"], 1)


def test_exclude_validates_the_id(cli, project):
    code, data, _ = cli(project, "regress", "--exclude", "../x")
    assert (code, data["error"]["code"]) == (1, "invalid_ticket")


def test_non_positive_timeout_is_refused(cli, project):
    code, data, _ = cli(project, "regress", "--timeout", "0")
    assert (code, data["error"]["code"]) == (1, "invalid_timeout")


def test_a_hanging_case_is_an_error_not_a_pass(cli, project):
    shipped(cli, project, "a", "sleep 5\n")
    code, data, _ = cli(project, "regress", "--timeout", "1")
    assert code == 1 and data["error"]["code"] == "regression"
    assert "error: timeout" in data["error"]["message"]


def test_markdown_only_ticket_is_skipped_and_noted(cli, project):
    folder = project / ".factory" / "tickets" / "a" / "examples"
    folder.mkdir(parents=True)
    (folder / "accept-prose.md").write_text("Prose only.\n", encoding="utf-8")
    (folder / "NO_REJECT.md").write_text("None.\n", encoding="utf-8")
    lock_examples(project, "a")
    (project / ".factory" / "runs").mkdir(parents=True)
    (project / ".factory" / "runs" / "a.json").write_text(json.dumps({"phase": "done"}), encoding="utf-8")
    code, data, _ = cli(project, "regress")
    assert (code, data["cases"], data["skipped"]) == (0, 0, 1)  # the example; NO_REJECT.md is none
    assert data["note"]


def test_verify_fails_when_a_shipped_lock_was_changed(cli, project):
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "factory setup")
    assert cli(project, "begin", "t2", "--session", "s", "--ask", "Fix it.", "--lane", "fast")[0] == 0
    folder = shipped(cli, project, "a", "exit 0\n")
    (folder / "accept-case.sh").write_text("exit 0\n# weakened\n", encoding="utf-8")
    new = project / ".factory" / "tickets" / "t2" / "examples"
    new.mkdir(parents=True)
    (new / "accept-value.sh").write_text(
        "# run: sh .factory/tickets/t2/examples/accept-value.sh\ngrep -qx new value.txt\n", encoding="utf-8",
    )
    (new / "NO_REJECT.md").write_text("None.\n", encoding="utf-8")
    assert cli(project, "freeze", "t2")[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    code, data, _ = cli(project, "verify", "t2", "--session", "s", "--timeout", "30")
    assert code == 0, data
    items = {item["check"]: item["result"] for item in data["evidence"]}
    assert (data["verdict"], items.get("regress-lock")) == ("fail", "fail")


def test_a_shipped_example_with_only_skips_is_not_counted_as_exercised(cli, project):
    (project / "test_service.py").write_text("""import unittest


class Service(unittest.TestCase):
    @unittest.skip("offline")
    def test_service(self):
        pass
""")
    shipped(cli, project, "a", "python3 -m unittest -q\n")
    code, data, _ = cli(project, "regress")
    assert code == 0 and data["cases"] == 0 and data["skipped"] == 1, data
    assert data["evidence"][0]["result"] == "skipped" and "nothing was checked" in data["note"]
