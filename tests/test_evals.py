"""Static shape of every plugin's eval cases (ARCHITECTURE.md AD-13): the documented case format.

These tests never run the evals; that happens only in the isolated runner.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from conftest import REPO

CASES = sorted(p.parent for p in REPO.glob("plugins/*/evals/*/prompt.md"))
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
KNOWN_TYPES = {"tool_used", "tool_order", "regex", "file_exists", "llm", "baseline"}


def _case_id(path: Path) -> str:
    return f"{path.parent.parent.name}/{path.name}"


def _grader_type(path: Path) -> str | None:
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    if not match:
        return None
    found = re.search(r"^type:\s*(\S+)\s*$", match.group(1), re.M)
    return found.group(1) if found else None


def test_cases_exist():
    assert len(CASES) > 40


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_graders_are_markdown_with_known_type(case: Path):
    graders = sorted((case / "graders").glob("*"))
    assert graders, "a case needs at least one grader"
    assert [g.name for g in graders if g.suffix != ".md"] == []
    assert {g.name: _grader_type(g) for g in graders if _grader_type(g) not in KNOWN_TYPES} == {}


@pytest.mark.parametrize("case", CASES, ids=_case_id)
def test_fixture_is_seeded_by_case_yaml(case: Path):
    if not (case / "fixture").is_dir():
        pytest.skip("no fixture")
    case_yaml = (case / "case.yaml").read_text(encoding="utf-8")
    assert f"name: {case.name}\n" in case_yaml and "scaffold_script: scaffold.sh" in case_yaml
    assert os.access(case / "scaffold.sh", os.X_OK)


@pytest.mark.parametrize("case", [c for c in CASES if (c / "scaffold.sh").is_file()], ids=_case_id)
def test_scaffold_seeds_a_git_repository(case: Path, tmp_path: Path):
    subprocess.run(["bash", str(case / "scaffold.sh")], cwd=tmp_path, check=True,
                   capture_output=True, text=True)
    log = subprocess.run(["git", "log", "--oneline"], cwd=tmp_path, check=True,
                         capture_output=True, text=True).stdout
    assert log.strip()
    installed = tmp_path / ".factory/installed.json"
    if installed.is_file():
        core = REPO / "plugins/factory/.claude-plugin/plugin.json"
        assert json.loads(installed.read_text())["core_version"] == json.loads(core.read_text())["version"]
