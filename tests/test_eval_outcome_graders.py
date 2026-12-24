"""The loop evals grade the end of a run, not only its steps: the record reaches done and the change is there."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import REPO

EVALS = REPO / "plugins/factory/evals"
CASES = {"loop-behaviour": "cli-version-flag", "loop-behaviour-bug": "sum-skips-first"}
FIXED = {
    "loop-behaviour": ("args = parser", "parser.add_argument('--version', action='version', version='0.1.0')\n    args = parser"),
    "loop-behaviour-bug": ("numbers[1:]", "numbers"),
}


def grader(case: str, name: str) -> dict[str, str]:
    text = (EVALS / case / "graders" / f"{name}.md").read_text(encoding="utf-8")
    return dict(re.findall(r"^(\w+): '?(.*?)'?$", text, re.M))


def passes(spec: dict[str, str], text: str) -> bool:
    found = re.search(spec["pattern"], text) is not None
    return not found if spec.get("match") == "not_contains" else found


@pytest.mark.parametrize("case,ticket", CASES.items())
def test_done_passes_only_a_finished_record(case: str, ticket: str):
    spec = grader(case, "done")
    assert spec["target"] == f"{{ source: file, path: .factory/runs/{ticket}.json }}"
    assert passes(spec, '{\n  "history": [],\n  "phase": "done",\n}')
    assert not passes(spec, '{\n  "history": [{"phase": "verify"}],\n  "phase": "integrate",\n}')


@pytest.mark.parametrize("case", CASES)
def test_change_made_fails_the_fixture_and_passes_the_fix(case: str):
    spec, source = grader(case, "change-made"), (EVALS / case / "fixture" / "cli.py").read_text(encoding="utf-8")
    old, new = FIXED[case]
    assert Path(re.search(r"path: (\S+)", spec["target"])[1]).name == "cli.py"
    assert not passes(spec, source) and passes(spec, source.replace(old, new))
