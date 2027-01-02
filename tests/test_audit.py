"""`factory audit`: collect is read-only, harness never shows values, save validates and is ignored."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, run_cli
from dynrepos import PYTHON_PYTEST, commit, make_repo

TOKEN = "sensitive-audit-fixture-value"


def run_all(root: Path, *args: str) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
    proc = subprocess.run([sys.executable, str(CLI), "--project", str(root), *args],
                          capture_output=True, text=True, cwd=root, env=env)
    return proc.returncode, proc.stdout + proc.stderr


def harness_repo(tmp_path: Path) -> Path:
    settings = {
        "env": {"API_TOKEN": TOKEN},
        "permissions": {"allow": ["Bash(git status)"], "deny": ["Bash(factory *)"]},
        "hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": f"check --key {TOKEN}"}]}]},
    }
    mcp = {"mcpServers": {"tracker": {"command": "tracker", "env": {"TRACKER_KEY": TOKEN}}}}
    root = make_repo(tmp_path / "harness", {
        **PYTHON_PYTEST,
        ".claude/settings.json": json.dumps(settings, indent=2),
        ".claude/settings.local.json": json.dumps({"env": {"LOCAL": TOKEN}}),
        ".mcp.json": json.dumps(mcp),
    })
    # a global excludes file may ignore local settings; this repo commits them on purpose
    subprocess.run(["git", "add", "-f", ".claude/settings.local.json"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "local"], cwd=root, check=True)
    return root


def test_harness_names_keys_and_never_values(tmp_path):
    root = harness_repo(tmp_path)
    for args in (("audit", "collect", "harness"), ("diagnose",)):
        code, output = run_all(root, *args)
        assert code == 0, output
        assert TOKEN not in output
    code, data, _ = run_cli(root, "audit", "collect", "harness")
    assert data["harness"]["env_keys"] == ["API_TOKEN"]
    assert data["harness"]["mcp"]["servers"] == ["tracker"]
    rules = {f["rule"] for f in data["candidates"]}
    assert {"denies_factory", "local_settings_tracked"} <= rules
    draft = tmp_path / "harness.json"
    draft.write_text(json.dumps({"kind": "harness", "findings": data["candidates"]}))
    assert run_cli(root, "audit", "save", "harness", "--file", str(draft))[0] == 0
    assert TOKEN not in (root / ".factory/audit/harness.json").read_text()


def test_collect_writes_only_the_ignored_drafts_folder(tmp_path):
    root = make_repo(tmp_path / "ro", {**PYTHON_PYTEST, "README.md": "See [gone](docs/gone.md).\n", "docs/a.md": "# A\n"})
    for kind in ("setup", "harness", "instructions", "comments", "docs", "deadcode"):
        code, data, raw = run_cli(root, "audit", "collect", kind)
        assert code == 0, raw
    status = subprocess.run(["git", "status", "--porcelain", "--ignored"], cwd=root, capture_output=True, text=True).stdout
    written = sorted(p.relative_to(root).as_posix() for p in (root / ".factory").rglob("*"))
    assert (status, written) == ("!! .factory/\n", [".factory/audit", ".factory/audit/.gitignore", ".factory/audit/drafts"])


def test_collect_and_save_work_in_an_empty_directory_that_is_not_a_repo(tmp_path):
    root = tmp_path / "empty"
    root.mkdir()
    code, data, raw = run_cli(root, "audit", "collect", "comments")
    assert (code, data["candidates"]) == (0, []), raw
    code, data, raw = save(root, tmp_path, "comments", {"kind": "comments", "findings": []})
    assert code == 0, raw
    assert (root / ".factory/audit/comments.json").is_file()


def test_save_rejects_a_finding_that_skips_its_citation(saved_repo, tmp_path):
    item = {"rule": "base_red", "confidence": "high", "summary": "s", "run": "python3 -m pytest -q"}
    code, data, _ = save(saved_repo, tmp_path, "setup", {"findings": [item]})
    assert (code, data["findings"], data["rejected"]["items"][0]["why"]) == (0, 0, "the finding needs a path")


def test_save_refuses_a_draft_without_a_findings_list(saved_repo, tmp_path):
    code, data, _ = save(saved_repo, tmp_path, "setup", {"findings": {}})
    assert (code, data["error"]["code"]) == (1, "invalid_report")


def test_an_unknown_kind_is_refused(tmp_path):
    root = make_repo(tmp_path / "k", PYTHON_PYTEST)
    code, data, _ = run_cli(root, "audit", "collect", "everything")
    assert (code, data["error"]["code"]) == (1, "invalid_kind")


def test_instructions_find_stale_refs_and_cite_duplicates_twice(tmp_path):
    root = make_repo(tmp_path / "instr", {
        **PYTHON_PYTEST,
        "CLAUDE.md": "# Notes\n\n- Never push to main.\n- Run `make lint` before a commit.\n- Code lives in `src/app.py`.\n",
        "AGENTS.md": "# Agents\n\n- Never push to main.\n",
        "src/other.py": "X = 1\n",
        "Makefile": "test:\n\tpython3 -m pytest -q\n",
    })
    code, data, raw = run_cli(root, "audit", "collect", "instructions")
    assert code == 0, raw
    by_rule = {}
    for finding in data["candidates"]:
        by_rule.setdefault(finding["rule"], []).append(finding)
    assert {(f["path"], f["line"]) for f in by_rule["dead_command"]} == {("CLAUDE.md", 4)}
    assert {(f["path"], f["line"]) for f in by_rule["stale_path"]} == {("CLAUDE.md", 5)}
    cites = by_rule["duplicate_rule"][0]["cites"]
    assert {(c["path"], c["line"]) for c in cites} == {("AGENTS.md", 3), ("CLAUDE.md", 3)}


@pytest.fixture
def saved_repo(tmp_path) -> Path:
    return make_repo(tmp_path / "save", {**PYTHON_PYTEST, "README.md": "# Readme\n"})


def save(root: Path, tmp_path: Path, kind: str, doc: dict):
    draft = tmp_path / f"{kind}-draft.json"
    draft.write_text(json.dumps(doc))
    return run_cli(root, "audit", "save", kind, "--file", str(draft))


def finding(**extra) -> dict:
    return {"path": "README.md", "line": 1, "quote": "# Readme", "rule": "stale_path", "confidence": "high", "summary": "s",
            **extra}


def rejected_why(data: dict) -> str:
    return data["rejected"]["items"][0]["why"]


def test_save_rejects_a_finding_without_a_line(saved_repo, tmp_path):
    item = finding()
    del item["line"]
    code, data, _ = save(saved_repo, tmp_path, "setup", {"findings": [item]})
    assert code == 0 and "integer line" in rejected_why(data)


def test_save_rejects_a_contradiction_without_two_citations(saved_repo, tmp_path):
    item = finding(rule="contradiction", cites=[{"path": "README.md", "line": 1}])
    code, data, _ = save(saved_repo, tmp_path, "setup", {"findings": [item]})
    assert code == 0 and "two citations" in rejected_why(data)


def test_save_rejects_a_path_outside_the_project(saved_repo, tmp_path):
    code, data, _ = save(saved_repo, tmp_path, "setup", {"findings": [finding(path="../x.md")]})
    assert code == 0 and "relative to the project" in rejected_why(data)


def test_a_saved_report_is_ignored_by_git_and_goes_stale_when_its_file_changes(saved_repo, tmp_path):
    item = finding(rule="contradiction", cites=[{"path": "README.md", "line": 1, "quote": "# Readme"},
                                                      {"path": "calc.py", "line": 1, "quote": "def add(a, b):"}])
    code, data, raw = save(saved_repo, tmp_path, "instructions", {"findings": [item]})
    assert code == 0, raw
    report = saved_repo / ".factory/audit/instructions.json"
    ignored = subprocess.run(["git", "check-ignore", "-q", str(report)], cwd=saved_repo)
    assert ignored.returncode == 0
    shown = run_cli(saved_repo, "audit", "show")[1]["reports"]["instructions"]
    assert (shown["findings"], shown["stale"]) == (1, False)
    (saved_repo / "calc.py").write_text("X = 2\n")
    shown = run_cli(saved_repo, "audit", "show", "instructions")[1]["reports"]["instructions"]
    assert (shown["stale"], shown["changed"]) == (True, ["calc.py"])
    assert run_cli(saved_repo, "diagnose")[1]["audits"]["instructions"]["stale"] is True


def test_setup_kind_flags_the_npm_placeholder_test_script(tmp_path):
    package = '{\n  "name": "x",\n  "scripts": {\n    "test": "echo \\"Error: no test specified\\" && exit 1"\n  }\n}\n'
    root = make_repo(tmp_path / "npm", {"package.json": package, "index.js": "module.exports = 1;\n"})
    code, data, raw = run_cli(root, "audit", "collect", "setup")
    assert code == 0, raw
    rules = {(f["rule"], f["path"], f["line"]) for f in data["candidates"]}
    assert ("missing_test_script", "package.json", 4) in rules


def test_setup_reports_a_red_base_beside_an_earlier_detection(tmp_path):
    root = make_repo(tmp_path / "red", {
        "units.py": "def to_minutes(hours):\n    return hours * 60\n",
        "test_units.py": "import unittest\nfrom units import to_minutes\nclass Units(unittest.TestCase):\n"
                         "    def test_hour(self): self.assertEqual(to_minutes(1), 60)\n",
    })
    code, first, raw = run_cli(root, "profile", "prove")
    assert code == 0 and first["recipe"]["commands"][0]["break"]["seen_failing"], raw
    (root / "units.py").write_text("def to_minutes(hours):\n    return hours * 59\n")
    commit(root)
    code, fresh, raw = run_cli(root, "profile", "prove")
    assert code == 0, raw
    command, = fresh["recipe"]["commands"]
    assert command["red"] and "earlier run" in command["note"]
    code, audit, raw = run_cli(root, "audit", "collect", "setup")
    assert code == 0, raw
    assert [item["rule"] for item in audit["candidates"]].count("base_red") == 1
    code, view, raw = run_cli(root, "diagnose")
    assert code == 0 and view["recipe"]["commands"][0]["red"] is True, raw
    (root / "units.py").write_text("def to_minutes(hours):\n    return hours * 60\n")
    commit(root)
    code, proof, raw = run_cli(root, "profile", "prove")
    assert code == 0 and not proof["recipe"]["commands"][0]["red"], raw
    code, audit, raw = run_cli(root, "audit", "collect", "setup")
    assert code == 0 and all(item["rule"] != "base_red" for item in audit["candidates"]), raw
