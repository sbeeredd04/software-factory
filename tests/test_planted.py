"""Planted breaks: a check never seen failing is recorded as unproven and reported as advisory."""

from __future__ import annotations

import subprocess
from pathlib import Path

from conftest import git, run_cli
from dynrepos import PYTHON_PYTEST, commit, make_repo
from factory_cli import planted

WEAK = {**PYTHON_PYTEST, "tests/test_calc.py": "from calc import add\n\n\ndef test_add():\n    add(1, 2)\n"}


def test_mutants_flip_operators_outside_strings():
    texts = [m["after"] for m in planted.mutants_of('if a == b and x:\n    s = "a == b"\n', True)]
    assert "if a != b and x:" in texts and "if a == b or x:" in texts
    assert not any('"a != b"' in text for text in texts)



ANSIBLE_MODULE = '''#!/usr/bin/python
# Copyright: 2 people
DOCUMENTATION = """
short_description: Tests reachability using ping from ICX 7000 series switches
options:
  count:
    description:
      - Number of packets to send. Value must be between 1 and 4294967294.
    default: 1
"""
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pkg import Hooks

def ping(count):
    """Send pings; True when every reply came back and none was lost."""
    "a bare string and a statement"
    sent = count + 1  # 3 retries
    return sent == count
'''


def test_mutants_skip_strings_docstrings_comments_and_type_checking():
    found = planted.mutants_of(ANSIBLE_MODULE, True)
    lines = ANSIBLE_MODULE.split("\n")
    assert {lines[m["line"] - 1].strip() for m in found} == {"sent = count + 1  # 3 retries", "return sent == count"}, found
    assert "    sent = count + 2  # 3 retries" in [m["after"] for m in found]


def test_js_mutants_skip_block_comments_template_literals_and_trailing_comments():
    text = "/*\n  value === 1\n*/\nconst q = `\n  a === b\n`;\nif (x === 1) {  // 2 tries\n"
    found = planted.mutants_of(text, False)
    assert {m["line"] for m in found} == {7}, found
    assert "if (x === 2) {  // 2 tries" in [m["after"] for m in found]


def test_config_example_and_docs_files_are_never_mutated(tmp_path):
    files = {".prettierrc.js": "module.exports = { semi: true };\n", "eslint.config.js": "export default [{ x: 1 === 1 }];\n",
             "examples/app.js": "if (a === b) {}\n", "docs/conf.py": "x = 1 == 1\n", "setup.py": "x = 1 == 1\n",
             "lib/real.js": "if (a === b) {}\n"}
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text)
    assert {m["file"] for m in planted.plan(tmp_path, sorted(files), "jest")} == {"lib/real.js"}
    assert planted.plan(tmp_path, sorted(files), "pytest") == []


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


def test_an_import_crash_at_collection_is_invalid_not_a_kill():
    green = {"result": "pass", "code": 0, "output": ""}
    conftest = "ImportError while loading conftest '/w/tests/conftest.py'.\ntests/conftest.py:3: in <module>"
    circular = ("E   ImportError: cannot import name 'Hooks' from partially initialized module 'pkg.hooks' "
                "(most likely due to a circular import)\n1 failed in 0.1s")
    assert planted.kill("pytest", green, {"result": "fail", "code": 4, "output": conftest}, None) == "invalid"
    assert planted.kill("pytest", green, {"result": "fail", "code": 1, "output": circular}, 1) == "invalid"
    assert planted.kill("go", green, {"result": "fail", "code": 1, "output": "import cycle not allowed\ncircular import"}, 1) == "invalid"


def test_a_pytest_kill_needs_exit_1():
    green = {"result": "pass", "code": 0, "output": ""}
    for code in (2, 3, 4, 5):
        assert planted.kill("pytest", green, {"result": "fail", "code": code, "output": "1 failed"}, 1) == "invalid"


def test_prove_sees_a_good_test_fail_on_a_mutant(tmp_path):
    root = make_repo(tmp_path / "good", PYTHON_PYTEST)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    found = data["recipe"]["commands"][0]["break"]
    assert (found["seen_failing"], found["how"]) == (True, "mutant"), found
    assert "break_attempts" not in data
    assert found["killed_by"].startswith("calc.py:2")
    assert subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout == ""


def test_a_test_that_asserts_nothing_stays_unproven(tmp_path):
    root = make_repo(tmp_path / "weak", WEAK)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    command = data["recipe"]["commands"][0]
    assert (command["status"], command["break"]["seen_failing"]) == ("proven", False), command
    check = ("test", command["command"])
    assert planted.unproven(data["recipe"], [check]) == [check]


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
    command, = profile.load(ctx)["commands"]
    assert command["break"]["seen_failing"] is True
    assert "earlier run" in command["note"]


def test_a_break_patch_that_misses_a_command_keeps_its_earlier_proof(tmp_path):
    root = make_repo(tmp_path / "keep", {**PYTHON_PYTEST, "notes.txt": "a\n"})
    assert run_cli(root, "profile", "prove")[0] == 0
    (root / "notes.txt").write_text("b\n")
    patch = subprocess.run(["git", "diff"], cwd=root, capture_output=True, text=True, check=True).stdout
    subprocess.run(["git", "checkout", "--", "notes.txt"], cwd=root, check=True)
    (tmp_path / "notes.patch").write_text(patch)
    code, data, raw = run_cli(root, "profile", "prove", "--break", str(tmp_path / "notes.patch"))
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["break"]["how"] == "mutant"
    assert data["break_attempts"][0]["result"] == "survived"


def test_explicit_break_reports_this_attempt_without_losing_previous_proof(tmp_path):
    root = make_repo(tmp_path / "attempt", {**PYTHON_PYTEST, "notes.txt": "a\n"})
    patch = tmp_path / "break.patch"

    def prove(change):
        patch.write_text(change)
        code, data, raw = run_cli(root, "profile", "prove", "--break", str(patch))
        assert code == 0, raw
        return data

    (root / "calc.py").write_text("def add(a, b):\n    return a - b\n")
    broken = git(root, "diff") + "\n"
    git(root, "restore", "calc.py")
    first = prove(broken)
    previous = first["recipe"]["commands"][0]["break"]
    assert previous["result"] == "killed"
    (root / "notes.txt").write_text("b\n")
    unrelated = git(root, "diff") + "\n"
    git(root, "restore", "notes.txt")
    for change, expected in ((unrelated, "survived"), ("bad patch\n", "invalid")):
        data = prove(change)
        assert data["recipe"]["commands"][0]["break"] == previous
        attempt, = data["break_attempts"]
        assert attempt["command"] == data["recipe"]["commands"][0]["command"]
        assert (attempt["kind"], attempt["result"], attempt["seen_failing"]) == ("test", expected, False)
    assert first["break_attempts"][0]["result"] == "killed"
    show = run_cli(root, "profile", "show")[1]
    assert show["commands"][0]["break"] == previous and "break_attempts" not in show
    assert "break_attempts" not in (root / ".factory/profile/recipe.toml").read_text()


def test_explicit_break_distinguishes_a_draft_test_from_the_committed_suite(tmp_path):
    root = make_repo(tmp_path / "draft", WEAK)
    patch = tmp_path / "subtract.patch"
    patch.write_text("--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a + b\n+    return a - b\n")
    args = ("profile", "prove", "--break", str(patch))
    test = "tests/test_calc.py"
    (root / test).write_text(PYTHON_PYTEST[test])
    code, draft, raw = run_cli(root, *args)
    assert code == 0, raw
    assert draft["recipe"]["proven_in"] == "scratch" and draft["break_attempts"][0]["result"] == "survived"
    assert "HEAD" in draft["break_scope"] and "uncommitted" in draft["break_scope"]
    assert "break_scope" not in (root / ".factory/profile/recipe.toml").read_text()
    git(root, "commit", "-qm", "Check the sum", "--", test)
    code, saved, raw = run_cli(root, *args)
    assert code == 0, raw
    assert saved["recipe"]["proven_in"] == "checkout" and saved["break_attempts"][0]["result"] == "killed"
    assert "break_scope" not in saved


def _verify_with_a_check_never_seen_failing(cli, project):
    from test_lean import DISCRIMINATING, SESSION, TICKET, begin, example, setup_committed
    setup_committed(cli, project)
    for rel, text in WEAK.items():
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(text, encoding="utf-8")
    assert cli(project, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    assert cli(project, "repair")[0] == 0  # set-checks adds the command to the permission profile
    commit(project)
    assert cli(project, "profile", "prove")[0] == 0
    code, data, _ = begin(cli, project)
    assert code == 0, data
    example(project, DISCRIMINATING)
    assert cli(project, "freeze", TICKET)[0] == 0
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    git(project, "add", "value.txt")
    git(project, "commit", "-q", "-m", "feat: the value")  # seal reports what the branch's commits hold
    return cli(project, "verify", TICKET, "--session", SESSION, "--timeout", "60")


def test_verify_lists_configured_checks_never_seen_failing(cli, project):
    code, data, _ = _verify_with_a_check_never_seen_failing(cli, project)
    assert code == 0 and data["unproven_checks"] == ["python3 -m pytest -q"], data
    assert "Advisory" in data["brief"] and "python3 -m pytest -q" in data["brief"], data["brief"]


def test_a_failed_planted_proof_blocks_neither_verify_nor_seal(cli, project):
    """H45n: the planted break caught nothing the revert check missed, so it is advisory only."""
    from test_lean import SESSION, TICKET
    code, data, _ = _verify_with_a_check_never_seen_failing(cli, project)
    assert code == 0 and data["verdict"] == "pass" and data["unproven_checks"], data
    recorded = (project / ".factory" / "profile" / "recipe.toml").read_text(encoding="utf-8")
    assert "seen_failing = false" in recorded, recorded
    code, data, _ = cli(project, "seal", TICKET, "--session", SESSION)
    assert code == 0 and data["phase"] == "done", data

def test_default_proof_distinguishes_a_miss_from_a_prior_detection(tmp_path):
    root = make_repo(tmp_path / "rerun", PYTHON_PYTEST)
    code, initial, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    prior = initial["recipe"]["commands"][0]["break"]
    assert prior["seen_failing"] and "break_attempts" not in initial
    check = root / "tests/test_calc.py"
    check.write_text(WEAK["tests/test_calc.py"])
    commit(root)
    check.write_text(PYTHON_PYTEST["tests/test_calc.py"])
    code, result, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    assert result["recipe"]["commands"][0]["break"] == prior
    attempt, = result["break_attempts"]
    assert attempt["result"] == "survived" and attempt["tried"] > 0
    assert "HEAD" in result["break_scope"]
    assert check.read_text() == PYTHON_PYTEST["tests/test_calc.py"]
    code, shown, raw = run_cli(root, "profile", "show")
    assert code == 0, raw
    assert "earlier run" in shown["commands"][0]["note"]
    assert shown["commands"][0]["break"] == prior
    assert "break_attempts" not in (root / ".factory/profile/recipe.toml").read_text()


def test_refresh_keeps_each_role_of_a_shared_command_separate(tmp_path):
    from factory_cli import profile
    from factory_cli.common import Context
    root = make_repo(tmp_path / "shared", PYTHON_PYTEST)
    cmd = "python3 -m pytest -q"
    code, proof, raw = run_cli(root, "profile", "prove", "--test", cmd, "--lint", cmd)
    assert code == 0, raw
    original = {row["kind"]: row["break"] for row in proof["recipe"]["commands"]}
    assert original["test"]["seen_failing"] and not original["lint"]["seen_failing"]
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# new inputs\n")
    commit(root)
    ctx = Context(project=root, plugin_root=Path("."))
    assert profile.ensure_fresh(ctx)["reproved"]
    assert {row["kind"]: row["break"] for row in profile.load(ctx)["commands"]} == original


def test_lint_evidence_does_not_cover_a_test_with_the_same_command():
    cmd = "make check"
    recipe = {"commands": [{"kind": "lint", "command": cmd, "break": {"seen_failing": True}}]}
    checks = [("test", cmd), ("lint", cmd), ("lint", "make style")]
    assert planted.unproven(recipe, checks) == [checks[0], checks[2]]
    assert planted.unproven(None, checks) == checks


def test_an_unreadable_detection_role_cannot_suppress_or_interrupt_advice():
    checks = [("test", "make check")]
    for key in ("kind", "command"):
        row = {"kind": "test", "command": "make check", "break": {"seen_failing": True}}
        row[key] = [row[key]]
        assert planted.unproven({"commands": [row]}, checks) == checks
