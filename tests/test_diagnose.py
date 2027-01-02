"""`factory diagnose`: read-only repo, harness and factory facts on two small fixture repos."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from conftest import run_cli
from dynrepos import NODE_TEST, PYTHON_PYTEST, make_repo


def snapshot(root: Path) -> tuple[str, str, str, str]:
    def out(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout
    return out("status", "--porcelain", "--ignored"), out("ls-files", "-s"), out("worktree", "list"), out("rev-parse", "HEAD")


def test_python_pytest_repo_is_read_without_a_change(tmp_path):
    root = make_repo(tmp_path / "py", PYTHON_PYTEST)
    before = snapshot(root)
    code, data, raw = run_cli(root, "diagnose")
    assert code == 0, raw
    assert snapshot(root) == before
    assert not (root / ".factory").exists()
    assert data["repo"]["languages"] == {"python": 2}
    tests = [c for c in data["repo"]["candidates"] if c["kind"] == "test"]
    assert tests[0]["command"] == "python3 -m pytest -q"
    assert tests[0]["source"].startswith("pyproject.toml:")
    assert data["factory"]["installed"] is False
    assert data["recipe"]["status"] == "missing"


def test_node_repo_names_npm_and_the_test_script(tmp_path):
    root = make_repo(tmp_path / "node", NODE_TEST)
    before = snapshot(root)
    code, data, raw = run_cli(root, "diagnose")
    assert code == 0, raw
    assert snapshot(root) == before
    assert data["repo"]["package_managers"] == [{"manager": "npm", "file": "package.json", "lockfile": False}]
    assert data["repo"]["languages"] == {"javascript": 2}
    test = next(c for c in data["repo"]["candidates"] if c["kind"] == "test")
    assert (test["command"], test["runner"], test["source"]) == ("npm test", "node-test", "package.json:5")


def test_diagnose_reports_ci_steps_and_instruction_files(tmp_path):
    files = {**PYTHON_PYTEST, "CLAUDE.md": "Run the tests.\n",
             ".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: python3 -m pytest -q\n"}
    root = make_repo(tmp_path / "ci", files)
    code, data, raw = run_cli(root, "diagnose")
    assert code == 0, raw
    assert data["repo"]["ci"]["commands"] == [
        {"file": ".github/workflows/ci.yml", "line": 4, "command": "python3 -m pytest -q", "recognised": True}]
    assert [doc["path"] for doc in data["repo"]["instructions"]] == ["CLAUDE.md"]


def test_diagnose_after_setup_reports_the_factory(project):
    assert run_cli(project, "setup")[0] == 0
    code, data, raw = run_cli(project, "diagnose")
    assert code == 0, raw
    assert data["factory"]["installed"] is True


@pytest.mark.skipif(shutil.which("node") is None or shutil.which("npm") is None, reason="node and npm not installed")
def test_prove_on_the_node_repo_counts_node_tests(tmp_path):
    root = make_repo(tmp_path / "node", NODE_TEST)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    test = next(c for c in data["recipe"]["commands"] if c["kind"] == "test")
    assert (test["status"], test["tests_counted"]) == ("proven", 1), test


def test_prove_on_the_python_repo_counts_pytest_tests(tmp_path):
    root = make_repo(tmp_path / "py", PYTHON_PYTEST)
    code, data, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    test = next(c for c in data["recipe"]["commands"] if c["kind"] == "test")
    assert (test["status"], test["tests_counted"]) == ("proven", 2), test


def test_diagnose_keeps_the_skip_warning_from_the_recipe(tmp_path):
    root = make_repo(tmp_path / "skip", {
        "tests/test_gate.py": "import unittest\nclass Gate(unittest.TestCase):\n"
                              "    @unittest.skip('offline')\n    def test_event(self): pass\n",
    })
    code, proof, raw = run_cli(root, "profile", "prove", "--test", "python3 -m unittest discover -s tests")
    assert code == 0, raw
    check, = proof["recipe"]["commands"]
    assert check["status"] == "proven" and check["tests_counted"] == 1
    assert "1 skipped" in check["note"]
    before = snapshot(root)
    code, report, raw = run_cli(root, "diagnose")
    assert code == 0, raw
    assert report["recipe"]["commands"][0]["note"] == check["note"]
    assert snapshot(root) == before
