"""Each changed test file is run by the runner of its language, not by the first configured command."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git, run_cli
from factory_cli import verify_scope
from factory_cli.verify_run import _repro_commands, _repro_judge, _without_runner
from test_first_run import set_up
from test_overturned import write
from test_test_files import opened, verified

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
    ([PYTEST], ["my tests/test_a.py"], [f"{PYTEST} 'my tests/test_a.py'"]),
])
def test_a_changed_test_is_run_by_the_runner_of_its_language(commands: list[str], files: list[str], planned: list[str]):
    assert _repro_commands(commands, files) == planned


@pytest.mark.parametrize(("command", "aimed"), [
    ("python3 -m pytest -q tests", f"python3 -m pytest -q {PY}"),
    ("pytest tests/test_b.py::test_b -x tests", f"pytest -x {PY}"),
    ("pytest --cov tests -c tests/pytest.ini --tb=short tests", f"pytest --cov tests -c tests/pytest.ini --tb=short {PY}"),
    ("pytest -k tests", f"pytest -k tests {PY}"),
    ("pytest -ra --strict-markers tests", f"pytest -ra --strict-markers {PY}"),
    ("cd tests && python3 -m pytest -q", "cd tests && python3 -m pytest -q"),
    ("pytest -q | tee log", "pytest -q | tee log"),
    (NODE, NODE),
])
def test_an_aimed_file_stands_in_place_of_the_paths_and_a_shell_line_runs_whole(tmp_path: Path, command: str, aimed: str):
    """Pasted behind `pytest -q tests` the file ran with the whole folder, and behind `cd app && pytest` it was not found."""
    (tmp_path / "tests").mkdir()
    for name in ("test_b.py", "pytest.ini"):
        (tmp_path / "tests" / name).write_text("")
    assert verify_scope.aim(command, [PY], tmp_path) == aimed


ADD = "def add(a, b):\n    return %s\n"
TEST_ADD = "from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"
TEST_FLOAT = TEST_ADD + "\n\ndef test_float():\n    assert isinstance(add(1, 2), float)\n"
INI = {"pytest.ini": "[pytest]\npythonpath = .\n", ".gitignore": "__pycache__/\n"}


def change_tests(data: dict) -> list[tuple[str, str]]:
    return [(entry["result"], entry["command"]) for entry in data["evidence"] if entry["check"] == "change-test"]


def test_a_test_that_was_red_before_does_not_stand_in_the_way_of_a_command_that_names_a_folder(project: Path):
    opened(project, "python3 -m pytest -q tests", {**INI, "calc.py": ADD % "a + b", "tests/test_calc.py": TEST_ADD,
                                                   "tests/test_old.py": "def test_old():\n    assert 1 == 2\n"})
    write(project, {"calc.py": ADD % "float(a + b)", "tests/test_calc.py": TEST_FLOAT})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", "python3 -m pytest -q tests/test_calc.py")]), data["evidence"]


def test_a_command_that_changes_folder_runs_whole(project: Path):
    opened(project, "cd . && python3 -m pytest -q", {**INI, "calc.py": ADD % "a + b", "tests/test_calc.py": TEST_ADD})
    write(project, {"calc.py": ADD % "float(a + b)", "tests/test_calc.py": TEST_FLOAT})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", "cd . && python3 -m pytest -q")]), data["evidence"]


def test_a_changed_helper_named_like_a_test_is_no_failing_test(project: Path):
    """It holds no test, so pytest ends with 5 there: that is no failure of the change."""
    opened(project, PYTEST, {**INI, "calc.py": ADD % "a + b", "tests/test_calc.py": TEST_ADD, "tests/test_utils.py": "PAIR = 1, 2\n"})
    write(project, {"calc.py": ADD % "float(a + b)", "tests/test_calc.py": TEST_FLOAT, "tests/test_utils.py": "PAIR = 2, 3\n"})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", f"{PYTEST} tests/test_calc.py"), ("skipped", f"{PYTEST} tests/test_utils.py")])


THRESHOLD = """import sys

called = set()


def pytest_configure(config):
    sys.setprofile(lambda frame, event, arg: called.add(frame.f_code.co_name) if frame.f_code.co_filename.endswith("calc.py") else None)


def pytest_sessionfinish(session, exitstatus):
    if not {"add", "mul"} <= called:
        session.exitstatus = 1
"""


def test_a_run_of_one_file_that_is_red_and_names_no_test_is_judged_on_the_whole_command(project: Path):
    """A coverage threshold fails every run of one file, on both sides, while the suite is green: no change could pass."""
    both = ADD + "\n\ndef mul(a, b):\n    return a * b\n"
    opened(project, PYTEST, {**INI, "conftest.py": THRESHOLD, "calc.py": both % "a + b", "tests/test_calc.py": TEST_ADD,
                             "tests/test_mul.py": "from calc import mul\n\n\ndef test_mul():\n    assert mul(2, 3) == 6\n"})
    write(project, {"calc.py": both % "float(a + b)", "tests/test_calc.py": TEST_FLOAT})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", PYTEST)]), data["evidence"]


def test_a_file_that_dies_without_naming_a_test_stays_a_failure_when_the_whole_run_is_red_too(project: Path):
    """Red on both sides, the whole run would only be inconclusive, and a kept behaviour could then pass beside it."""
    opened(project, PYTEST, {**INI, "calc.py": ADD % "a + b", "tests/test_calc.py": TEST_ADD})
    write(project, {"calc.py": ADD % "float(a + b)", "tests/test_calc.py": "import os\n\n\ndef test_dies():\n    os._exit(1)\n"})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("fail", [("fail", f"{PYTEST} tests/test_calc.py")]), data["evidence"]


def test_a_reproduction_is_judged_like_a_change_test(project: Path):
    """Its commit may touch a helper named like a test, and a threshold may fail every run of one file."""
    both = ADD + "\n\ndef mul(a, b):\n    return a * b\n"
    opened(project, PYTEST, {**INI, "conftest.py": THRESHOLD, "calc.py": both % "a + b", "tests/test_calc.py": TEST_ADD,
                             "tests/test_utils.py": "ONE = 1\n", "tests/test_mul.py": "from calc import mul\n\n\ndef test_mul():\n    assert mul(2, 3) == 6\n"}, kind="bug")
    write(project, {"tests/test_calc.py": TEST_FLOAT, "tests/test_utils.py": "ONE = 1.0\n"}, "test(calc): reproduce t1")
    write(project, {"calc.py": both % "float(a + b)"}, "fix(calc): a float")
    data = verified(project)
    repro = [(entry["result"], entry["command"]) for entry in data["evidence"] if entry["check"] == "bug-repro"]
    assert (data["verdict"], repro) == ("pass", [("pass", PYTEST)]), data["evidence"]
    none = {"result": "fail", "code": 5, "detail": "no tests ran"}
    assert _repro_judge(f"{PYTEST} tests/test_utils.py", none, none)["result"] == "skipped"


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
