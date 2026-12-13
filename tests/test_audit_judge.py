"""`audit save` refuses a report that leaves a kernel candidate unjudged and records uncovered files."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import run_cli
from dynrepos import make_repo

REPO = {
    "lib/a.py": "import os  # noqa\n# TODO handle the empty case\nX = 1\n",
    "lib/b.py": "import sys  # noqa: E402\n",
    "web/c.js": "export const y = 2;\n",
}
TODO = "todo_no_ticket:lib/a.py:2"
BARE = "bare_suppression:lib/a.py:1"
CODE = "code_only_suppression:lib/b.py:1"


@pytest.fixture
def repo(tmp_path) -> Path:
    return make_repo(tmp_path / "judge", REPO)


def save(root: Path, kind: str, draft: dict) -> tuple[int, dict]:
    path = root.parent / f"{kind}.draft.json"
    path.write_text(json.dumps({"kind": kind, **draft}))
    code, data, _ = run_cli(root, "audit", "save", kind, "--file", str(path))
    return code, data


def candidates(root: Path, kind: str = "comments") -> dict[str, dict]:
    return {c["id"]: c for c in run_cli(root, "audit", "collect", kind)[1]["candidates"]}


def kept(candidate: dict) -> dict:
    return {k: candidate[k] for k in ("path", "line", "rule", "confidence", "summary", "quote")}


def test_every_suppression_and_ticketless_todo_is_a_candidate(repo):
    assert set(candidates(repo)) == {TODO, BARE, CODE}


def test_a_report_that_leaves_a_candidate_unjudged_is_refused_with_its_id(repo):
    code, data = save(repo, "comments", {"findings": [], "dropped": [{"ids": [TODO, BARE], "reason": "ok"}]})
    assert code == 1 and CODE in data["error"]["message"]


def test_a_drop_without_a_reason_is_refused(repo):
    code, data = save(repo, "comments", {"findings": [], "dropped": [{"ids": [TODO, BARE, CODE]}]})
    assert (code, data["error"]["code"]) == (1, "invalid_report")


def test_candidates_kept_by_id_or_candidate_field_and_dropped_are_counted(repo):
    found = candidates(repo)
    findings = [kept(found[TODO]), {**kept(found[BARE]), "rule": "stale_comment", "candidate": BARE}]
    code, data = save(repo, "comments", {"findings": findings, "dropped": [{"id": CODE, "reason": "import order"}],
                                         "covered": ["lib/a.py", "lib/b.py", "web/c.js"]})
    assert (code, data["candidates"], data["uncovered"]["count"]) == (0, {"candidates": 3, "kept": 2, "dropped": 1}, 0)


def test_in_scope_files_no_pass_covered_are_reported(repo):
    draft = {"findings": [], "dropped": [{"ids": [TODO, BARE, CODE], "reason": "r"}], "covered": ["lib/a.py"]}
    code, data = save(repo, "comments", draft)
    assert (code, data["uncovered"]) == (0, {"count": 2, "files": ["lib/b.py", "web/c.js"]})
    assert run_cli(repo, "audit", "show", "comments")[1]["reports"]["comments"]["uncovered"] == 2


def test_deadcode_is_judged_without_a_scope(repo):
    data = run_cli(repo, "audit", "collect", "deadcode")[1]
    assert data["mode"] == "judge" and "scope" not in data and "read_for" not in data


def test_hybrid_kinds_say_what_to_read_for(repo):
    data = run_cli(repo, "audit", "collect", "comments")[1]
    assert "restates_code" in data["read_for"] and data["scope"]["chunks"]


def test_a_code_counts_as_a_reason_when_the_project_says_so(repo):
    (repo / ".factory").mkdir(exist_ok=True)
    (repo / ".factory" / "overrides.toml").write_text("[audit]\ncode_is_reason = true\n", encoding="utf-8")
    assert set(candidates(repo)) == {TODO, BARE}
