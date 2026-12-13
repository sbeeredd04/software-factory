"""`factory profile prove`: candidate commands proven in a scratch worktree, re-proved lazily."""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

from conftest import run_cli
from dynrepos import PYTHON_PYTEST, commit, make_repo
from factory_cli import profile, protect, tier
from factory_cli.common import Context


def ctx_for(root: Path) -> Context:
    return Context(project=root, plugin_root=Path("."))


def worktrees(root: Path) -> str:
    return subprocess.run(["git", "worktree", "list"], cwd=root, capture_output=True, text=True, check=True).stdout


def tracked_changes(root: Path) -> str:
    out = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True, check=True).stdout
    return "".join(line + "\n" for line in out.splitlines() if not line.endswith(".factory/"))


def test_prove_writes_a_recipe_with_input_hashes_that_tomllib_reads(tmp_path):
    root = make_repo(tmp_path / "py", PYTHON_PYTEST)
    before = worktrees(root)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    recipe = tomllib.loads((root / ".factory/profile/recipe.toml").read_text())
    assert recipe["status"] == "proven"
    command = recipe["commands"][0]
    assert command["command"] == "python3 -m pytest -q"
    inputs = {item["path"]: item["sha256"] for item in command["inputs"]}
    assert len(inputs["pyproject.toml"]) == 64
    assert worktrees(root) == before
    assert tracked_changes(root) == ""


def test_zero_tests_is_broken(tmp_path):
    root = make_repo(tmp_path / "empty", {"pytest.ini": "[pytest]\n", "calc.py": "X = 1\n"})
    code, data, raw = run_cli(root, "profile", "prove", "--test", "python3 -m pytest -q")
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["status"] == "broken"
    assert data["recipe"]["status"] == "broken"


def test_exit_127_is_broken(tmp_path):
    root = make_repo(tmp_path / "missing", PYTHON_PYTEST)
    code, data, raw = run_cli(root, "profile", "prove", "--test", "no-such-test-runner-here")
    assert code == 0, raw
    assert (data["recipe"]["commands"][0]["status"], data["recipe"]["commands"][0]["exit"]) == ("broken", 127)


def test_a_red_base_is_proven_and_marked_red(tmp_path):
    files = {**PYTHON_PYTEST, "tests/test_red.py": "def test_red():\n    assert False\n"}
    root = make_repo(tmp_path / "red", files)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    command = data["recipe"]["commands"][0]
    assert (command["status"], command["red"]) == ("proven", True), command


def test_prove_runs_the_committed_tree_not_the_working_copy(tmp_path):
    root = make_repo(tmp_path / "dirty", PYTHON_PYTEST)
    (root / "tests" / "test_calc.py").write_text("def test_broken(:\n")
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    assert data["recipe"]["commands"][0]["status"] == "proven"
    assert (root / "tests" / "test_calc.py").read_text() == "def test_broken(:\n"


def test_show_marks_the_recipe_stale_when_an_input_changes(tmp_path):
    root = make_repo(tmp_path / "stale", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    assert run_cli(root, "profile", "show")[1]["stale"] is False
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# changed\n")
    code, data, _ = run_cli(root, "profile", "show")
    assert (data["stale"], data["changed"]) == (True, ["pyproject.toml"])


def test_begin_reproves_a_stale_recipe_and_is_unchanged_without_one(tmp_path):
    root = make_repo(tmp_path / "begin", PYTHON_PYTEST)
    assert run_cli(root, "setup")[0] == 0
    commit(root, "setup")
    code, data, raw = run_cli(root, "begin", "t1", "--session", "s", "--ask", "Fix it.", "--lane", "fast")
    assert code == 0, raw
    assert "recipe" not in data
    assert run_cli(root, "profile", "prove")[0] == 0
    with (root / "pyproject.toml").open("a") as handle:
        handle.write("# changed\n")
    commit(root)
    code, data, raw = run_cli(root, "begin", "t2", "--session", "s2", "--ask", "Fix it.", "--lane", "fast")
    assert code == 0, raw
    assert data["recipe"] == {"status": "proven", "reproved": True, "changed": ["pyproject.toml"]}
    assert run_cli(root, "profile", "show")[1]["stale"] is False


def test_the_verify_backstop_breaks_the_recipe_on_exit_127_or_zero_tests(tmp_path):
    root = make_repo(tmp_path / "backstop", PYTHON_PYTEST)
    assert run_cli(root, "profile", "prove")[0] == 0
    ctx = ctx_for(root)
    narrowed = {"python3 -m pytest -q tests/none.py": {"code": 5, "output": "no tests ran"}}
    assert profile.backstop(ctx, narrowed)["broken_by"] == []
    passed = {"python3 -m pytest -q": {"code": 0, "output": "2 passed in 0.01s"}}
    assert profile.backstop(ctx, passed)["broken_by"] == []
    result = profile.backstop(ctx, {"python3 -m pytest -q": {"code": 127, "output": "not found"}})
    assert result["status"] == "broken"
    assert run_cli(root, "profile", "show")[1]["status"] == "broken"


def test_the_guard_protects_the_recipe_and_audit_reports(tmp_path):
    root = make_repo(tmp_path / "guard", PYTHON_PYTEST)
    ctx = ctx_for(root)
    for rel in ("profile/recipe.toml", "audit/docs.json"):
        reason = protect.protected_block(ctx, root / ".factory" / rel)
        assert reason and "factory kernel state" in reason


def test_tier_does_not_count_recipe_or_audit_rewrites():
    for path in (".factory/profile/recipe.toml", ".factory/audit/docs.json", ".factory/runs/t.json"):
        assert tier._BOOKKEEPING.match(path)
    assert not tier._BOOKKEEPING.match(".factory/tickets/t/ticket.md")
