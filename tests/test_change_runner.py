"""Each changed test file is run by the runner of its language, not by the first configured command."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git, run_cli
from factory_cli.verify_run import _repro_commands, _without_runner
from test_first_run import set_up

PYTEST, GO, NODE = "python3 -m pytest -q", "go test ./...", "npm test"
PY, TS = "tests/test_a.py", "web/a.test.ts"


@pytest.mark.parametrize(("commands", "files", "planned"), [
    ([PYTEST, NODE], [PY, TS], [f"{PYTEST} {PY}", NODE]),
    ([NODE, PYTEST], [PY], [f"{PYTEST} {PY}"]),
    ([NODE, PYTEST], [TS], [NODE]),
    ([PYTEST, GO], ["a/x_test.go"], ["go test -count=1 ./a"]),
    ([PYTEST], [TS], []),
    ([NODE], [PY, TS], [NODE]),
    ([PYTEST], [], [PYTEST]),
    ([PYTEST], ["tests/test a.py"], [f"{PYTEST} 'tests/test a.py'"]),
])
def test_a_changed_test_is_run_by_the_runner_of_its_language(commands: list[str], files: list[str], planned: list[str]):
    assert _repro_commands(commands, files) == planned


@pytest.mark.parametrize(("commands", "missed"), [([PYTEST], [TS]), ([PYTEST, NODE], []), ([GO], [PY, TS])])
def test_a_file_that_no_runner_takes_is_known(commands: list[str], missed: list[str]):
    assert _without_runner(commands, [PY, TS]) == missed


def test_verify_says_which_test_nothing_runs_and_judges_by_the_rest(project: Path):
    set_up(run_cli, project)
    code, data, _ = run_cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting")
    assert code == 0, data
    (project / "greet.py").write_text("WORD = 'hello'\n")
    (project / "test_greet.py").write_text("from greet import WORD\n\n\ndef test_word():\n    assert WORD == 'hello'\n")
    (project / "conftest.py").write_text("")
    (project / "greet.test.ts").write_text("test('word', () => {})\n")
    git(project, "add", "greet.py", "test_greet.py", "conftest.py", "greet.test.ts")
    git(project, "commit", "-qm", "feat: greet")
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s1", "--timeout", "60")
    assert code == 0 and data["verdict"] == "pass", data
    change = [(entry["result"], entry["command"]) for entry in data["evidence"] if entry["check"] == "change-test"]
    assert change == [("skipped", ""), ("pass", f"{PYTEST} test_greet.py")]
    assert "no configured test command runs greet.test.ts" in next(e["detail"] for e in data["evidence"] if e["result"] == "skipped" and e["check"] == "change-test")
