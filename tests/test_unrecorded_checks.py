"""A project with no test command on record, such as one that began empty: verify uses the runner its own files name."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import git
from factory_cli import facts
from test_first_run import begin
from test_overturned import write

ADD = "def add(a, b):\n    return a + b\n"
PYTEST_STYLE = "from sums import add\n\n\ndef test_add():\n    assert add(1, 2) == {}\n"
UNITTEST_STYLE = ("import unittest\n\nfrom sums import add\n\n\nclass Sums(unittest.TestCase):\n    def test_add(self):\n"
                  "        self.assertEqual(add(1, 2), {})\n")
NODE_STYLE = ("import test from 'node:test';\nimport assert from 'node:assert/strict';\nimport {{ add }} from './sums.mjs';\n\n"
              "test('add', () => assert.equal(add(1, 2), {}));\n")


@pytest.fixture
def fresh(cli, tmp_path: Path) -> Path:
    """A project that began empty, set up without a check, with a run open on it."""
    project = tmp_path / "p"
    project.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "test@example.com"), ("config", "user.name", "Test")):
        git(project, *args)
    for args in (("setup",), ("config", "set-checks"), ("setup", "--commit")):
        code, data = cli(project, *args)[:2]
        assert code == 0, data
    assert begin(cli, project)[0] == 0
    return project


def verify(cli, project: Path, files: dict[str, str]) -> dict:
    write(project, files)
    code, data = cli(project, "verify", "t1", "--session", "s", "--timeout", "60")[:2]
    assert code == 0, data
    return data


@pytest.mark.parametrize("style", [PYTEST_STYLE, UNITTEST_STYLE], ids=["pytest", "unittest"])
@pytest.mark.parametrize(("expected", "verdict"), [("3", "pass"), ("4", "fail")])
def test_a_python_test_is_run_by_its_runner(cli, fresh: Path, style: str, expected: str, verdict: str):
    """Run as a plain script, a pytest file tests nothing and exits 0: a wrong test earned the pass."""
    assert verify(cli, fresh, {"sums.py": ADD, "test_sums.py": style.format(expected)})["verdict"] == verdict


@pytest.mark.parametrize("name", ["test_sums.py", "check scripts/test_sums.py"])
def test_a_file_of_bare_asserts_is_still_run_as_a_script(cli, fresh: Path, name: str):
    """No runner collects it, so it stays the plain script it is, also in a folder whose name holds a space."""
    script = "import sys\n\nsys.path.insert(0, '.')\nfrom sums import add\n\nassert add(1, 2) == 3\n"
    assert verify(cli, fresh, {"sums.py": ADD, name: script})["verdict"] == "pass"


@pytest.mark.parametrize(("files", "commands"), [
    ({"test_a.py": UNITTEST_STYLE}, ["python3 -m unittest discover -s ."]),
    ({"sums_test.py": UNITTEST_STYLE}, ["python3 -m unittest discover -s . -p '*_test.py'"]),
    ({"tests/test_a.py": UNITTEST_STYLE, "tests/b_test.py": UNITTEST_STYLE},
     ["python3 -m unittest discover -s tests -p '*_test.py'", "python3 -m unittest discover -s tests"]),
    ({"tests/test_a.py": UNITTEST_STYLE, "tests/test_b.py": PYTEST_STYLE}, ["python3 -m pytest -q"]),
    ({"tests/test_a.py": "import unittest\n\n\nclass A(unittest.TestCase):\n    pass\n\n\ndef test_b():\n    pass\n"}, ["python3 -m pytest -q"]),
    ({"test_a.py": "assert True\n"}, []),
])
def test_the_runner_is_the_one_that_sees_every_test_of_the_project(project: Path, files: dict[str, str], commands: list[str]):
    """Chosen by the first test file, unittest never ran a test function in a second one, nor a TestCase in sums_test.py."""
    write(project, files)
    assert facts.test_commands(project) == commands


@pytest.mark.parametrize(("name", "old", "new"),
                         [("sums_test.py", UNITTEST_STYLE, UNITTEST_STYLE), ("tests/test_sub.py", UNITTEST_STYLE, PYTEST_STYLE)],
                         ids=["a TestCase in sums_test.py", "a test function beside an older TestCase"])
def test_a_wrong_change_with_a_red_test_does_not_pass_under_any_name_or_style(cli, fresh: Path, name: str, old: str, new: str):
    """python3 sums_test.py runs no test and ends with 0, and unittest does not see a test function: both earned the pass."""
    write(fresh, {"sums.py": ADD, ".gitignore": "__pycache__/\n", "tests/test_add.py" if "/" in name else "add_test.py": old.format(3)})
    assert verify(cli, fresh, {"sums.py": ADD.replace("a + b", "a - b"), name: new.format(3)})["verdict"] == "fail"


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
@pytest.mark.parametrize(("expected", "verdict"), [("3", "pass"), ("4", "fail")])
def test_a_node_test_is_run_without_a_package_file(cli, fresh: Path, expected: str, verdict: str):
    data = verify(cli, fresh, {"sums.mjs": "export const add = (a, b) => a + b;\n", "sums.test.mjs": NODE_STYLE.format(expected)})
    assert data["verdict"] == verdict
