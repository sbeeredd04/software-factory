"""Checks proven by a planted break: a check never seen failing is recorded as unproven."""

from __future__ import annotations

import subprocess
from pathlib import Path

from conftest import run_cli
from dynrepos import PYTHON_PYTEST, commit, make_repo
from factory_cli import planted

WEAK = {**PYTHON_PYTEST, "tests/test_calc.py": "from calc import add\n\n\ndef test_add():\n    add(1, 2)\n"}


def test_mutants_flip_operators_outside_strings():
    texts = [m["after"] for m in planted.mutants_of('if a == b and x:\n    s = "a == b"\n', True)]
    assert "if a != b and x:" in texts and "if a == b or x:" in texts
    assert not any('"a != b"' in text for text in texts)


def test_plan_puts_files_a_test_is_named_after_first(tmp_path):
    root = make_repo(tmp_path / "p", {**PYTHON_PYTEST, "other.py": "def f(a):\n    return a > 1\n"})
    picked = planted.plan(root, ["other.py", "calc.py", "tests/test_calc.py"], "pytest")
    assert picked and picked[0]["file"] == "calc.py"
    assert all(not item["file"].startswith("tests/") for item in picked)


def test_kill_classes():
    green = {"result": "pass", "code": 0, "output": ""}
    assert planted.kill("pytest", green, {"result": "pass", "code": 0, "output": ""}, 2) == "survived"
    assert planted.kill("pytest", green, {"result": "fail", "code": 1, "output": "1 failed"}, 2) == "killed"
    assert planted.kill("pytest", green, {"result": "fail", "code": 2, "output": "SyntaxError: x"}, 0) == "invalid"
    assert planted.kill("pytest", green, {"result": "fail", "code": 127, "output": ""}, 2) == "invalid"


def test_prove_sees_a_good_test_fail_on_a_mutant(tmp_path):
    root = make_repo(tmp_path / "good", PYTHON_PYTEST)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    found = data["recipe"]["commands"][0]["break"]
    assert (found["seen_failing"], found["how"]) == (True, "mutant"), found
    assert found["killed_by"].startswith("calc.py:2")
    assert subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout == ""


def test_a_test_that_asserts_nothing_stays_unproven(tmp_path):
    root = make_repo(tmp_path / "weak", WEAK)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    command = data["recipe"]["commands"][0]
    assert (command["status"], command["break"]["seen_failing"]) == ("proven", False), command
    assert planted.unproven(data["recipe"], [command["command"]]) == [command["command"]]


def test_lint_needs_a_break_patch_and_is_proven_by_one(tmp_path):
    files = {**PYTHON_PYTEST, "lint.py": "import sys, pathlib\n"
             "sys.exit(1 if 'TODO' in pathlib.Path('calc.py').read_text() else 0)\n"}
    root = make_repo(tmp_path / "lint", files)
    lint = "python3 lint.py"
    assert run_cli(root, "config", "set-checks", "--lint", lint)[0] == 0
    commit(root)
    code, data, raw = run_cli(root, "profile", "prove", "--lint", lint)
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["break"]["seen_failing"] is False
    (root / "calc.py").write_text("def add(a, b):\n    return a + b  # TODO\n")
    patch = subprocess.run(["git", "diff"], cwd=root, capture_output=True, text=True, check=True).stdout
    subprocess.run(["git", "checkout", "--", "calc.py"], cwd=root, check=True)
    (tmp_path / "break.patch").write_text(patch)
    code, data, raw = run_cli(root, "profile", "prove", "--lint", lint, "--break", str(tmp_path / "break.patch"))
    assert code == 0, raw
    found = data["recipe"]["commands"][0]["break"]
    assert (found["seen_failing"], found["how"]) == (True, "break patch"), found


def test_a_missing_break_patch_is_refused(tmp_path):
    root = make_repo(tmp_path / "nopatch", PYTHON_PYTEST)
    code, data, _raw = run_cli(root, "profile", "prove", "--break", str(tmp_path / "absent.patch"))
    assert code == 1 and data["error"]["code"] == "invalid_break", data


def test_the_lazy_reprove_carries_the_break_record_forward(tmp_path):
    from factory_cli import profile
    from factory_cli.common import Context
    root = make_repo(tmp_path / "lazy", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# changed\n")
    commit(root)
    ctx = Context(project=root, plugin_root=Path("."))
    recipe = profile.ensure_fresh(ctx)
    assert recipe is not None
    assert profile.load(ctx)["commands"][0]["break"]["seen_failing"] is True
