"""Each changed test file is tried with every recorded command that can run it, and by its own path when none loads it."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git, run_cli
from factory_cli import facts, verify_scope
from factory_cli.verify_run import _repro_judge, _tries
from test_first_run import set_up
from test_overturned import write
from test_test_files import opened, verified

PYTEST, GO, NODE, UNITTEST = "python3 -m pytest -q", "go test ./...", "npm test", "python3 -m unittest"
PY, TS = "tests/test_a.py", "web/a.test.ts"


@pytest.mark.parametrize(("commands", "files", "tries"), [
    ([PYTEST, NODE], [PY, TS], {PY: [f"{PYTEST} {PY}", NODE], TS: [NODE]}),
    ([NODE, PYTEST], [PY], {PY: [f"{PYTEST} {PY}", NODE]}),
    ([NODE, "make test"], [TS], {TS: [NODE, "make test"]}),
    ([PYTEST, GO], ["a/x_test.go"], {"a/x_test.go": ["go test -count=1 ./a"]}),
    ([PYTEST], [TS], {TS: []}),
    ([GO], [PY, TS], {PY: [], TS: []}),
    ([NODE], [PY, TS], {PY: [NODE], TS: [NODE]}),
    ([PYTEST], [], {}),
    ([PYTEST], ["my tests/test_a.py"], {"my tests/test_a.py": [f"{PYTEST} 'my tests/test_a.py'"]}),
    ([UNITTEST, NODE], [TS], {TS: [NODE]}),
    ([], ["test_a.py", "tests/run.sh", TS], {"test_a.py": ["python3 test_a.py"], "tests/run.sh": ["sh tests/run.sh"], TS: []}),
])
def test_a_changed_test_is_tried_with_every_command_that_can_run_it(commands: list[str], files: list[str], tries: dict):
    """Aimed where the runner takes a path, and first; a runner of another language is left out, and an empty list says
    that nothing can run the file."""
    assert _tries(commands, files) == tries


@pytest.mark.parametrize(("command", "loaded"), [
    (UNITTEST, ["test_a.py", "pkg/test_b.py"]),
    (f"{UNITTEST} discover -s tests", ["tests/test_c.py"]),
    (f"{UNITTEST} discover -s . -p '*_test.py'", ["d_test.py"]),
    (f"{UNITTEST} discover tests '*_c.py'", ["tests/test_c.py"]),
    (f"{UNITTEST} -v --start-directory=pkg", ["pkg/test_b.py"]),
    (f"{UNITTEST} tests/test_c.py", ["tests/test_c.py"]),
])
def test_unittest_loads_what_its_pattern_fits_below_its_start_and_only_in_packages(tmp_path: Path, command: str, loaded: list[str]):
    """What discovery leaves out never ran, so verify has to know it: such a file is run by its own path."""
    files = ["test_a.py", "d_test.py", "pkg/__init__.py", "pkg/test_b.py", "tests/test_c.py", "tests/unit/test_e.py", "plain/test_f.py",
             "test g.py"]
    for name in files:
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text("")
    assert [name for name in files if facts.discovers(command, name, tmp_path)] == loaded
    path = "tests/unit/test_e.py"
    assert _tries([command], [path], tmp_path)[path] == ([command] if path in loaded else [f"{UNITTEST} {path}"])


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


@pytest.mark.parametrize(("other", "result", "verdict"), [("greet.test.ts", "fail", "fail"), ("tests/seed.sql", "skipped", "pass")])
def test_a_changed_test_that_nothing_can_run_fails_verify_and_a_file_that_only_lies_with_the_tests_does_not(
        project: Path, other: str, result: str, verdict: str):
    """A test that never ran may be red, so the right test beside it earns no pass; a helper has nothing to run."""
    set_up(run_cli, project)
    code, data, _ = run_cli(project, "begin", "t1", "--session", "s1", "--ask", "Fix the greeting")
    assert code == 0, data
    write(project, {"greet.py": "WORD = 'hello'\n", "test_greet.py": "from greet import WORD\n\n\ndef test_word():\n    assert WORD == 'hello'\n",
                    "conftest.py": "", other: "test('word', () => {})\n"}, "feat: greet")
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s1", "--timeout", "60")
    assert code == 0 and data["verdict"] == verdict, data
    change = [(entry["result"], entry["command"]) for entry in data["evidence"] if entry["check"] == "change-test"]
    assert change == [(result, ""), ("pass", f"{PYTEST} test_greet.py")]
    assert f"no recorded test command runs {other}" in next(e["detail"] for e in data["evidence"] if e["check"] == "change-test")


def begun(project: Path, files: dict[str, str], *commands: str) -> Path:
    """A project with these files and a run open on it; without commands verify finds the runner by the files."""
    write(project, {".gitignore": "__pycache__/\n", **files})
    checks = [("config", "set-checks", *(part for command in commands for part in ("--test", command)))] if commands else []
    for args in (("setup",), *checks, ("setup", "--commit"), ("begin", "t1", "--session", "s", "--lane", "fast", "--ask", "change")):
        code, data, _ = run_cli(project, *args)
        assert code == 0, data
    return project


def test_a_changed_test_passes_by_the_second_command_when_the_first_does_not_load_it(project: Path):
    """Judged by the first command alone, right work covered by the second could never pass."""
    one, two = "sh web/say.test.js", "sh api/say.test.js"
    begun(project, {"web/say.txt": "old\n", "web/say.test.js": "grep -qx old web/say.txt\n",
                    "api/say.txt": "old\n", "api/say.test.js": "grep -qx old api/say.txt\n"}, one, two)
    write(project, {"api/say.txt": "new\n", "api/say.test.js": "grep -qx new api/say.txt\n"})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", two)]), data["evidence"]


CASE = "import unittest\n\nfrom app.calc import %s\n\n\nclass T(unittest.TestCase):\n    def test_it(self):\n        self.assertEqual(%s, %s)\n"
CALC = "def add(a, b):\n    return a + b\n"


@pytest.mark.parametrize("place", ["app/test_sub.py", "tests/unit/test_sub.py"])
@pytest.mark.parametrize(("sub", "verdict", "result"), [("a + b", "fail", "fail"), ("a - b", "pass", "pass")])
def test_a_changed_unittest_file_that_discovery_leaves_out_is_run_by_its_own_path(project: Path, place: str, sub: str, verdict: str, result: str):
    """Beside the code, or in a folder without __init__.py, it never ran: a red test of the change passed behind a right one."""
    begun(project, {"app/__init__.py": "", "app/calc.py": CALC, "tests/test_add.py": CASE % ("add", "add(1, 2)", 3)})
    write(project, {"app/calc.py": CALC + "\n\ndef mul(a, b):\n    return a * b\n\n\ndef sub(a, b):\n    return %s\n" % sub,
                    "tests/test_mul.py": CASE % ("mul", "mul(2, 3)", 6), place: CASE % ("sub", "sub(3, 2)", 1)})
    data = verified(project)
    assert data["verdict"] == verdict, data["evidence"]
    assert (result, f"{UNITTEST} {place}") in change_tests(data), data["evidence"]


def test_unittest_files_under_two_names_are_each_judged_by_the_command_that_loads_them(project: Path):
    flat = CASE.replace("app.calc", "calc")
    begun(project, {"calc.py": CALC, "add_test.py": flat % ("add", "add(1, 2)", 3)})
    write(project, {"calc.py": CALC + "\n\ndef sub(a, b):\n    return a - b\n", "test_sub.py": flat % ("sub", "sub(3, 2)", 1)})
    data = verified(project)
    assert (data["verdict"], change_tests(data)) == ("pass", [("pass", f"{UNITTEST} discover -s .")]), data["evidence"]
