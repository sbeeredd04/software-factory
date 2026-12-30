"""Chunked audits: each chunk draft is checked and stored on its own; the final save assembles them.

Also covers a save that rejects bad items and keeps the rest, and a short quote that is a whole comment.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from conftest import run_cli
from dynrepos import covered, make_repo
from factory_cli import audit_cite
from test_audit_judge import BARE, CODE, LIB, REPO, TODO, candidates, kept, save

DROPS = [{"ids": [TODO, BARE], "reason": "out of scope here"},
         {"id": CODE, "reason": "import order", "quote": "must load after the path hook"}]


@pytest.fixture
def repo(tmp_path) -> Path:
    return make_repo(tmp_path / "chunks", REPO)


def chunk(root: Path, n: int, draft: dict) -> tuple[int, dict]:
    path = root / ".factory" / "audit" / "drafts" / f"comments.chunk-{n}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"kind": "comments", **draft}))
    code, data, _ = run_cli(root, "audit", "save", "comments", "--chunk", str(n))
    return code, data


def test_next_names_a_chunk_its_files_candidates_and_draft(repo):
    code, data, _ = run_cli(repo, "audit", "next", "comments", "--chunk", "1")
    assert (code, data["files"], data["chunk_draft"]) == (0, LIB, ".factory/audit/drafts/comments.chunk-1.json")
    assert {c["id"] for c in data["candidates"]} == {TODO, BARE, CODE}


def test_a_chunk_save_stores_the_chunk_and_names_what_is_left(repo):
    code, data = chunk(repo, 1, {"findings": [], "dropped": DROPS[:1], "covered": covered(repo, ["lib/a.py"])})
    assert (code, data["uncovered"], data["unjudged"]["ids"]) == (0, ["lib/b.py"], [CODE])
    assert (repo / ".factory/audit/chunks/comments.1.json").is_file()
    assert run_cli(repo, "audit", "next", "comments")[1]["chunk"] == 1


def test_a_chunk_save_with_a_false_covered_entry_is_refused(repo):
    code, data = chunk(repo, 1, {"findings": [], "covered": [{"path": "lib/a.py", "lines": 99, "last": "X = 1"}]})
    assert (code, data["error"]["code"]) == (1, "invalid_report")


def test_chunks_are_merged_by_the_final_save_and_then_cleared(repo):
    assert chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})[0] == 0
    assert run_cli(repo, "audit", "next", "comments")[1]["chunk"] == 2
    assert chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})[0] == 0
    code, data, raw = run_cli(repo, "audit", "save", "comments")
    assert (code, data["complete"], data["candidates"]["dropped"], data["candidates"]["drops_refused"]) == (0, True, 1, 2), raw
    assert not list((repo / ".factory/audit/chunks").glob("*")) and not list((repo / ".factory/audit/drafts").glob("*"))


def test_a_save_with_rejected_items_keeps_the_chunks_for_a_fixed_save(repo):
    bad = {"path": "lib/a.py", "line": 3, "quote": "handle the empty case", "rule": "stale_comment",
           "confidence": "high", "summary": "s"}
    assert chunk(repo, 1, {"findings": [bad], "dropped": DROPS, "covered": covered(repo, LIB)})[0] == 0
    assert chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})[0] == 0
    code, data, raw = run_cli(repo, "audit", "save", "comments")
    assert (code, data["rejected"]["count"], data["rejected"]["items"][0]["chunk"]) == (0, 1, 1), raw
    assert "kept" in data and (repo / ".factory/audit/chunks/comments.1.json").is_file()
    assert chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})[0] == 0
    code, data, raw = run_cli(repo, "audit", "save", "comments")
    assert (code, data["rejected"]["count"], data["complete"], "kept" in data) == (0, 0, True, False), raw
    report = json.loads((repo / ".factory/audit/comments.json").read_text())
    assert report["chunks"]["stored"] == [1, 2] and not list((repo / ".factory/audit/chunks").glob("*"))


def test_next_lists_candidates_outside_every_chunk(repo):
    code, data, _ = run_cli(repo, "audit", "next", "comments")
    assert (code, data["outside_chunks"]) == (0, [])


def test_a_repeat_chunk_save_replaces_the_chunk(repo):
    chunk(repo, 1, {"findings": [], "covered": covered(repo, ["lib/a.py"])})
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})
    code, data, _ = run_cli(repo, "audit", "save", "comments")
    assert (code, data["candidates"]["dropped"], data["candidates"]["unjudged"], data["rejected"]["count"]) == (0, 1, 0, 0)


def test_assembly_with_a_chunk_missing_is_refused_unless_partial(repo):
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    code, data, _ = run_cli(repo, "audit", "save", "comments")
    assert (code, data["error"]["code"]) == (1, "invalid_report") and "chunk 2 is not stored" in data["error"]["message"]
    code, data, _ = run_cli(repo, "audit", "save", "comments", "--partial", "out of budget")
    assert (code, data["complete"], data["uncovered"]["files"]) == (0, False, ["web/c.js"])


def test_a_stored_chunk_goes_stale_when_its_files_change(repo):
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    (repo / "lib/d.py").write_text("Y = 2\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "more"], cwd=repo, check=True)
    code, data, _ = run_cli(repo, "audit", "save", "comments")
    assert code == 1 and "stale (save again): 1" in data["error"]["message"]


def test_one_bad_quote_is_rejected_and_the_other_findings_save(repo):
    found = candidates(repo)
    good = {**kept(found[TODO]), "rule": "stale_comment", "candidate": TODO}
    bad = {"path": "lib/a.py", "line": 3, "quote": "handle the empty case", "rule": "stale_comment",
           "confidence": "high", "summary": "s"}
    code, data = save(repo, "comments", {"findings": [good, bad], "dropped": DROPS[1:] + [{"id": BARE, "reason": "r",
                                         "quote": "x"}], "covered": covered(repo, ["lib/a.py", "lib/b.py", "web/c.js"])})
    assert (code, data["findings"], data["rejected"]["count"]) == (0, 2, 1)
    assert "on line 2" in data["rejected"]["items"][0]["why"]
    assert run_cli(repo, "audit", "show", "comments")[1]["reports"]["comments"]["rejected"] == 1


def test_a_kept_candidate_whose_finding_is_rejected_stays_a_finding(repo):
    found = candidates(repo)
    wrong = {**kept(found[TODO]), "quote": "a quote that is not there"}
    code, data = save(repo, "comments", {"findings": [wrong], "dropped": DROPS[1:] + [{"id": BARE, "reason": "r"}],
                                         "covered": covered(repo, ["lib/a.py", "lib/b.py", "web/c.js"])})
    report = json.loads((repo / ".factory/audit/comments.json").read_text())
    restored = [f for f in report["findings"] if f.get("id") == TODO]
    assert code == 0 and restored and "does not contain" in restored[0]["finding_rejected"]


@pytest.mark.parametrize("quote, holds", [("# exit", True), ("exit", True), ("exi", False), ("(1)", False)])
def test_a_short_quote_holds_when_it_is_the_whole_comment(tmp_path, quote, holds):
    root = make_repo(tmp_path / "short", {"run.py": "import sys\nsys.exit(1)  # exit\n"})
    cite = {"path": "run.py", "line": 2, "quote": quote}
    assert (audit_cite.problem(root, "comments", cite, {}) is None) == holds


def test_one_draft_for_several_chunks_is_refused_and_names_audit_next(repo):
    path = repo / ".factory/audit/drafts/comments.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    every = covered(repo, [*LIB, "web/c.js"])
    path.write_text(json.dumps({"kind": "comments", "findings": [], "dropped": DROPS, "covered": every}))
    code, data, _ = run_cli(repo, "audit", "save", "comments")
    assert (code, data["error"]["code"]) == (1, "invalid_report")
    assert "chunks 1, 2 are not stored" in data["error"]["message"] and "factory audit next comments" in data["error"]["message"]


def test_a_single_chunk_repo_still_saves_from_one_draft(tmp_path):
    root = make_repo(tmp_path / "one", {"lib/a.py": "X = 1\n", "lib/b.py": "Y = 2\n"})
    path = root / ".factory/audit/drafts/comments.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"kind": "comments", "findings": [], "covered": covered(root, ["lib/a.py", "lib/b.py"])}))
    code, data, _ = run_cli(root, "audit", "save", "comments")
    assert (code, data["complete"]) == (0, True)


def test_wait_returns_when_every_chunk_is_stored(repo):
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})
    code, data, _ = run_cli(repo, "audit", "wait", "comments", "--timeout", "5")
    assert (code, data["done"], data["stored"], data["missing"]) == (0, True, [1, 2], [])


def test_wait_times_out_naming_the_chunks_still_missing(repo):
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    code, data, _ = run_cli(repo, "audit", "wait", "comments", "--timeout", "1")
    assert (code, data["error"]["code"]) == (1, "wait_timeout") and "not stored: 2" in data["error"]["message"]


def test_wait_sees_a_chunk_stored_while_it_waits(repo):
    from conftest import PLUGIN
    from factory_cli import audit
    from factory_cli.common import Context

    ctx = Context(project=repo, plugin_root=PLUGIN)
    calls = []

    def scope():
        calls.append(1)
        if len(calls) == 2:
            chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})
        return audit._chunks(ctx, "comments", audit.facts.git_files(repo))[0], audit._head(repo)

    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    out = audit.audit_chunks.wait(ctx, "comments", scope, timeout=10, poll=0.01)
    assert (out["done"], len(calls)) == (True, 2)


@pytest.mark.parametrize("args, code", [(["deadcode"], "no_scope"), (["comments", "--timeout", "0"], "invalid_timeout")])
def test_wait_refuses_a_kind_without_chunks_and_a_bad_timeout(repo, args, code):
    assert run_cli(repo, "audit", "wait", *args)[1]["error"]["code"] == code


def finish(repo: Path) -> dict:
    chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})
    code, data, raw = run_cli(repo, "audit", "save", "comments")
    assert (code, data["complete"], data["rejected"]["count"]) == (0, True, 0), raw
    return data


def test_a_chunk_save_after_the_final_report_is_refused_and_wait_is_done(repo):
    finish(repo)
    code, data = chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})
    assert (code, data["error"]["code"]) == (1, "report_final") and "complete" in data["error"]["message"]
    assert not list((repo / ".factory/audit/chunks").glob("*"))
    code, data, _ = run_cli(repo, "audit", "wait", "comments", "--timeout", "1")
    assert (code, data["done"], data["final"]) == (0, True, True)


def test_a_new_commit_reopens_chunk_saves(repo):
    finish(repo)
    (repo / "lib/d.py").write_text("Y = 2\n")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "more"], cwd=repo, check=True)
    code, data = chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, [*LIB, "lib/d.py"])})
    assert code == 0, data


def test_a_save_with_rejected_items_leaves_chunk_saves_open(repo):
    bad = {"path": "lib/a.py", "line": 3, "quote": "handle the empty case", "rule": "stale_comment",
           "confidence": "high", "summary": "s"}
    chunk(repo, 1, {"findings": [bad], "dropped": DROPS, "covered": covered(repo, LIB)})
    chunk(repo, 2, {"findings": [], "covered": covered(repo, ["web/c.js"])})
    assert run_cli(repo, "audit", "save", "comments")[1]["rejected"]["count"] == 1
    assert chunk(repo, 1, {"findings": [], "dropped": DROPS, "covered": covered(repo, LIB)})[0] == 0
