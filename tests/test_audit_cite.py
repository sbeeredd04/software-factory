"""`audit save` rejects citations that do not hold and keeps the rest; `audit collect` gives quotes and a chunked scope."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import run_cli
from dynrepos import covered, make_repo
from factory_cli import audit_scope

REPO = {
    "notes.md": "# Notes\n\nSee `lib/gone.py` for the parser.\n",
    "lib/shapes.py": "def area(w, h):\n    # multiply width by height\n    return w * h\n",
}


@pytest.fixture
def repo(tmp_path) -> Path:
    return make_repo(tmp_path / "cite", REPO)


def save(root: Path, kind: str, findings: list[dict]) -> tuple[int, dict]:
    """Save findings; every kernel candidate not among them is dropped and every in-scope file is
    covered, so only citations are tested."""
    collected = run_cli(root, "audit", "collect", kind)[1]
    candidates = collected.get("candidates", [])
    in_scope = [rel for chunk in (collected.get("scope") or {"chunks": []})["chunks"] for rel in chunk["files"]]
    kept = {f"{f.get('rule')}:{f.get('path')}:{f.get('line')}" for f in findings}
    dropped = [{"id": c["id"], "reason": "not the subject of this test"} for c in candidates if c["id"] not in kept]
    draft = root.parent / f"{kind}.draft.json"
    draft.write_text(json.dumps({"kind": kind, "findings": findings, "dropped": dropped, "covered": covered(root, in_scope)}))
    code, data, _ = run_cli(root, "audit", "save", kind, "--file", str(draft))
    return code, data


def item(**cite) -> dict:
    return {"rule": "restates_code", "confidence": "high", "summary": "s", **cite}


def test_a_quote_on_the_cited_line_is_saved(repo):
    code, data = save(repo, "comments", [item(path="lib/shapes.py", line=2, quote="#   multiply width by  height")])
    assert (code, data["findings"]) == (0, 1)


def rejected(data: dict) -> list[str]:
    return [r["why"] for r in data["rejected"]["items"]]


def test_a_quote_that_is_on_another_line_is_rejected_with_its_line(repo):
    code, data = save(repo, "comments", [item(path="lib/shapes.py", line=3, quote="multiply width by height")])
    assert (code, data["findings"]) == (0, 0) and "on line 2" in rejected(data)[0]


@pytest.mark.parametrize("cite", [
    {"path": "lib/shapes.py", "line": 2, "quote": "divide the area"},
    {"path": "lib/shapes.py", "line": 2},
    {"path": "lib/shapes.py", "line": 9, "quote": "return"},
    {"path": "lib/missing.py", "line": 1, "quote": "def"},
    {"path": "lib/shapes.py", "line": 2, "quote": "# mul"},
])
def test_a_citation_that_does_not_hold_is_rejected_and_the_save_goes_on(repo, cite):
    good = item(path="lib/shapes.py", line=2, quote="multiply width by height")
    code, data = save(repo, "comments", [item(**cite), good])
    assert (code, data["findings"], data["rejected"]["count"]) == (0, 1, 1)


def test_a_bad_second_citation_is_rejected(repo):
    cites = [{"path": "notes.md", "line": 1, "quote": "# Notes"}, {"path": "notes.md", "line": 2, "quote": "parser"}]
    finding = {**item(path="notes.md", line=1, quote="Notes"), "rule": "contradiction", "cites": cites}
    assert save(repo, "instructions", [finding])[1]["rejected"]["count"] == 1


@pytest.mark.parametrize("cites", [[{"path": "lib/shapes.py"}], None, [{"path": "/etc/hosts", "line": 0}],
                                   [{"path": "../x.py", "line": 0}]])
def test_extra_citations_of_any_rule_are_checked(repo, cites):
    finding = {**item(path="notes.md", line=1, quote="# Notes"), "rule": "wrong_fact", "cites": cites}
    code, data = save(repo, "docs", [finding])
    assert (code, data["findings"], data["rejected"]["count"]) == (0, 0, 1)


def test_lines_are_counted_like_the_read_tool(tmp_path):
    root = make_repo(tmp_path / "ff", {"page.py": "A = 1\f# page two\nB = 2  # the second value\n"})
    assert save(root, "comments", [item(path="page.py", line=2, quote="the second value")])[0] == 0


def test_whole_file_citations_need_no_quote(repo):
    code, _ = save(repo, "docs", [item(path="notes.md", line=0), item(path="lib", line=0)])
    assert code == 0


def test_a_whole_file_citation_of_a_missing_file_is_rejected(repo):
    assert "does not exist" in rejected(save(repo, "docs", [item(path="lib/gone.py", line=0)])[1])[0]


def test_setup_may_cite_the_repo_or_an_absent_settings_file(repo):
    code, _ = save(repo, "setup", [item(path=".", line=0), item(path=".claude/settings.json", line=0)])
    assert code == 0


def test_a_harness_finding_that_quotes_a_line_is_rejected(repo):
    assert "line 0" in rejected(save(repo, "harness", [item(path="notes.md", line=1, quote="# Notes")])[1])[0]


def test_collect_findings_carry_quotes_and_save_as_they_are(repo):
    code, data, raw = run_cli(repo, "audit", "collect", "docs")
    assert code == 0 and data["mode"] == "hybrid", raw
    assert data["candidates"] and all(f["quote"] for f in data["candidates"])
    assert save(repo, "docs", data["candidates"])[0] == 0


def test_collect_scope_lists_the_files_to_read(repo):
    data = run_cli(repo, "audit", "collect", "comments")[1]
    assert [c["files"] for c in data["scope"]["chunks"]] == [["lib/shapes.py"]]


def test_fact_kinds_have_no_scope(repo):
    data = run_cli(repo, "audit", "collect", "setup")[1]
    assert data["mode"] == "facts" and "scope" not in data


def test_a_directory_over_the_budget_is_split_and_every_file_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(audit_scope, "BUDGET", 50)
    files = {f"src/{part}/m{n}.py": "x = 1\n" * 4 for part in ("a", "b") for n in range(3)}
    files |= {f"flat/f{n}.py": "y = 2\n" * 4 for n in range(5)}
    root = make_repo(tmp_path / "big", files)
    out = audit_scope.scope(root, "comments", sorted(files))
    listed = [rel for chunk in out["chunks"] for rel in chunk["files"]]
    assert sorted(listed) == sorted(files) and all(c["bytes"] <= 50 for c in out["chunks"])


@pytest.mark.parametrize("rel, kind, expected", [
    ("CHANGELOG.md", "docs", False), ("CLAUDE.md", "docs", False), ("CLAUDE.md", "instructions", True),
    ("node_modules/x/index.js", "comments", False), ("app.min.js", "comments", False), ("lib/a.py", "comments", True),
])
def test_scope_by_kind(rel, kind, expected):
    assert audit_scope.in_scope(kind, rel) is expected
