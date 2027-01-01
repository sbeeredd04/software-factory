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


def test_python_discovery_stops_when_pytest_is_certain_and_reads_again(project: Path, monkeypatch):
    write(project, {"test_a.py": "assert True\n", "test_b.py": UNITTEST_STYLE,
                    "test_c.py": PYTEST_STYLE, "test_d.py": UNITTEST_STYLE})
    read, seen = facts.read_text, []

    def observe(path):
        if path.suffix == ".py":
            seen.append(path.name)
        return read(path)

    monkeypatch.setattr(facts, "read_text", observe)
    assert facts.test_commands(project) == ["python3 -m pytest -q"]
    assert seen == ["test_a.py", "test_b.py", "test_c.py"]
    seen.clear()
    assert facts.candidates(project)[0]["source"] == "test_a.py:1"
    assert seen == ["test_a.py", "test_b.py", "test_c.py"]
    seen.clear()
    (project / "test_c.py").write_text(UNITTEST_STYLE)
    assert facts.test_commands(project) == ["python3 -m unittest discover -s ."]
    assert seen == ["test_a.py", "test_b.py", "test_c.py", "test_d.py"]


@pytest.mark.parametrize("config", [False, True])
def test_python_candidate_needs_a_collected_test_for_automatic_use(project: Path, config: bool):
    write(project, {"test_a.py": "assert True\n", **({"pytest.ini": "[pytest]\n"} if config else {})})
    assert facts.candidates(project)[0]["source"] == ("pytest.ini:1" if config else "test_a.py:1")
    assert facts.test_commands(project) == []
    (project / "test_b.py").write_text(UNITTEST_STYLE)
    command = "python3 -m pytest -q" if config else "python3 -m unittest discover -s ."
    assert facts.test_commands(project) == [command]


@pytest.mark.parametrize("package", [False, True])
def test_earlier_root_test_can_still_reject_a_change_in_tests(cli, project: Path, package: bool):
    files = {"sums.py": ADD, "test_old.py": UNITTEST_STYLE.format(3),
             "tests/test_zero.py": UNITTEST_STYLE.replace("1, 2", "1, 0").format(1)}
    if package:
        files.update({"tests/__init__.py": "", "tests/check_helpers.py": "EXPECTED = 1\n"})
        files["tests/test_zero.py"] = "from check_helpers import EXPECTED\n" + files["tests/test_zero.py"]
    write(project, files)
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert begin(cli, project)[0] == 0
    new = UNITTEST_STYLE.replace("1, 2", "1, 1").format(0)
    result = verify(cli, project, {"sums.py": ADD.replace("a + b", "a - b"), "tests/test_new.py": new})
    assert result["verdict"] == "fail"
    assert any(e["check"] == "test" and e["result"] == "fail" and "-1 != 3" in e["detail"] for e in result["evidence"])


def test_unittest_discovery_pairs_each_pattern_with_its_own_root(project: Path):
    write(project, {"tests/test_live.py": UNITTEST_STYLE, "tests/test_again.py": UNITTEST_STYLE,
                    "old reports/batch/__init__.py": "", "old reports/batch/totals_test.py": UNITTEST_STYLE})
    commands = facts.test_commands(project)
    assert commands == ["python3 -m unittest discover -s 'old reports' -p '*_test.py'",
                        "python3 -m unittest discover -s tests"]
    assert facts.discovers(commands[0], "old reports/batch/totals_test.py", project)
    candidates = [c for c in facts.candidates(project) if c["runner"] == "unittest"]
    assert [c["command"] for c in candidates] == commands
    assert [c["source"] for c in candidates] == ["old reports/batch/totals_test.py:1", "tests/test_again.py:1"]


def test_unittest_discovery_retains_other_names_and_safe_roots(project: Path):
    names = ["tests/test_new.py", "tests/price_tests.py", "tests/OldTest.py",
             "-old case/tests/pay_spec.py", "owner's copy/test_rate.py"]
    write(project, {"./" + name: UNITTEST_STYLE for name in names})
    commands = facts.test_commands(project)
    assert len(commands) == 5
    assert all(sum(facts.discovers(command, name, project) for command in commands) == 1 for name in names)


def test_unittest_keeps_an_existing_tests_import_root(cli, project: Path):
    old = UNITTEST_STYLE.replace("import unittest", "import unittest\nfrom check_helpers import EXPECTED")
    write(project, {"sums.py": ADD, "tests/__init__.py": "", "tests/check_helpers.py": "EXPECTED = 3\n",
                    "tests/price_test.py": old.format("EXPECTED")})
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert begin(cli, project)[0] == 0
    result = verify(cli, project, {"sums.py": ADD.replace("a + b", "a + b + 1"), "tests/test_new.py": UNITTEST_STYLE.format(4)})
    assert result["verdict"] == "fail"
    assert any(e["check"] == "test" and e["result"] == "fail" and "4 != 3" in e["detail"] for e in result["evidence"])
