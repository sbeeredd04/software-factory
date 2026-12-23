"""`audit save` rejects unjudged candidates and refuses unread files; `guide` and `next` keep the flow single-command."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, run_cli
from dynrepos import covered, make_repo

REPO = {
    "lib/a.py": "import os  # noqa\n# TODO handle the empty case\nX = 1\n",
    "lib/b.py": "# sys must load after the path hook below\nHOOK = 1\nimport sys  # noqa: E402\n",
    "web/c.js": "export const y = 2;\n",
}
TODO = "todo_no_ticket:lib/a.py:2"
BARE = "bare_suppression:lib/a.py:1"
CODE = "code_only_suppression:lib/b.py:3"


@pytest.fixture
def repo(tmp_path) -> Path:
    return make_repo(tmp_path / "judge", REPO)


ALL = ["lib/a.py", "lib/b.py", "web/c.js"]
LIB = ["lib/a.py", "lib/b.py"]
JUDGED = {"findings": [], "dropped": [{"ids": [TODO, BARE, CODE], "reason": "r"}]}


def write_draft(root: Path, kind: str, draft: dict) -> Path:
    path = root / ".factory" / "audit" / "drafts" / f"{kind}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"kind": kind, **draft}))
    return path


def store_chunks(root: Path, kind: str, draft: dict) -> dict:
    """With more than one chunk the kernel takes covered files only from stored chunks, so move
    each chunk's covered entries into its chunk draft and save it; the rest stays in the draft."""
    if kind not in ("instructions", "comments", "docs") or not isinstance(draft.get("covered"), list):
        return draft
    count = run_cli(root, "audit", "next", kind)[1]["chunks"]
    if count < 2:
        return draft
    for n in range(1, count + 1):
        files = run_cli(root, "audit", "next", kind, "--chunk", str(n))[1]["files"]
        mine = [c for c in draft["covered"] if isinstance(c, dict) and c.get("path") in files]
        if mine:
            write_draft(root, f"{kind}.chunk-{n}", {"covered": mine}).write_text(json.dumps({"kind": kind, "covered": mine}))
            assert run_cli(root, "audit", "save", kind, "--chunk", str(n))[0] == 0
    return {k: v for k, v in draft.items() if k != "covered"}


def save(root: Path, kind: str, draft: dict, *extra: str) -> tuple[int, dict]:
    path = write_draft(root, kind, store_chunks(root, kind, draft))
    code, data, _ = run_cli(root, "audit", "save", kind, "--draft", str(path.relative_to(root)), *extra)  # project-relative
    return code, data


def candidates(root: Path, kind: str = "comments") -> dict[str, dict]:
    return {c["id"]: c for c in run_cli(root, "audit", "collect", kind)[1]["candidates"]}


def kept(candidate: dict) -> dict:
    return {k: candidate[k] for k in ("path", "line", "rule", "confidence", "summary", "quote")}


def test_every_suppression_and_ticketless_todo_is_a_candidate(repo):
    assert set(candidates(repo)) == {TODO, BARE, CODE}


def test_a_candidate_left_unjudged_is_rejected_by_id_and_the_report_is_incomplete(repo):
    code, data = save(repo, "comments", {"findings": [], "dropped": [{"ids": [TODO, BARE], "reason": "ok"}],
                                         "covered": covered(repo, ALL)})
    assert (code, data["complete"], data["candidates"]["unjudged"]) == (0, False, 1)
    assert [(r["id"], r["why"][:11]) for r in data["rejected"]["items"]] == [(CODE, "not judged:")]


def test_a_drop_without_a_reason_is_rejected_and_its_candidates_stay_unjudged(repo):
    code, data = save(repo, "comments", {"findings": [], "dropped": [{"ids": [TODO, BARE, CODE]}],
                                         "covered": covered(repo, ALL)})
    assert (code, data["rejected"]["count"], data["candidates"]["unjudged"]) == (0, 4, 3)


def test_candidates_kept_by_id_or_candidate_field_and_dropped_are_counted(repo):
    found = candidates(repo)
    findings = [kept(found[TODO]), {**kept(found[BARE]), "rule": "stale_comment", "candidate": BARE}]
    code, data = save(repo, "comments", {"findings": findings, "dropped": [{"id": CODE, "reason": "import order",
                                                                     "quote": "must load after the path hook"}],
                                         "covered": covered(repo, ALL)})
    assert (code, data["candidates"], data["uncovered"]["count"]) == (0, {"candidates": 3, "kept": 2, "dropped": 1, "drops_refused": 0, "unjudged": 0}, 0)


def test_a_hybrid_save_with_unread_files_is_refused_and_names_them(repo):
    code, data = save(repo, "comments", {**JUDGED, "covered": covered(repo, ["lib/a.py", "web/c.js"])})
    assert (code, data["error"]["code"]) == (1, "invalid_report")
    assert "lib/b.py." in data["error"]["message"] and "--partial" in data["error"]["message"]


def test_a_partial_save_is_kept_and_shown_incomplete(repo):
    code, data = save(repo, "comments", {**JUDGED, "covered": covered(repo, LIB)}, "--partial", "ran out of time")
    assert (code, data["uncovered"], data["complete"]) == (0, {"count": 1, "files": ["web/c.js"]}, False)
    shown = run_cli(repo, "audit", "show", "comments")[1]["reports"]["comments"]
    assert (shown["uncovered"], shown["incomplete"], shown["partial"], shown["read"]) == (1, True, "ran out of time", "2 of 3 files read")


def test_a_partial_save_needs_one_whole_chunk_read(repo):
    code, data = save(repo, "comments", {**JUDGED, "covered": covered(repo, ["lib/a.py"])}, "--partial", "out of time")
    assert (code, data["error"]["code"]) == (1, "invalid_report") and "one whole chunk" in data["error"]["message"]


def test_a_relative_draft_path_is_read_from_the_project_root(repo):
    write_draft(repo, "comments", store_chunks(repo, "comments", {**JUDGED, "covered": covered(repo, ALL)}))
    out = subprocess.run([sys.executable, str(CLI), "--project", str(repo), "audit", "save", "comments", "--draft",
                          ".factory/audit/drafts/comments.json"], cwd=repo / "lib", capture_output=True, text=True)
    assert out.returncode == 0, out.stdout


def test_a_partial_save_needs_a_reason(repo):
    assert save(repo, "comments", {**JUDGED, "covered": []}, "--partial", " ")[0] == 1


def test_a_full_save_is_complete_and_not_marked_incomplete(repo):
    code, data = save(repo, "comments", {**JUDGED, "covered": covered(repo, ALL)})
    assert (code, data["complete"]) == (0, True)
    assert "incomplete" not in run_cli(repo, "audit", "show", "comments")[1]["reports"]["comments"]


def test_diagnose_carries_the_incomplete_mark_and_the_files_read(repo):
    save(repo, "comments", {**JUDGED, "covered": covered(repo, LIB)}, "--partial", "large repo")
    shown = run_cli(repo, "diagnose")[1]["audits"]["comments"]
    assert (shown["incomplete"], shown["read"]) == (True, "2 of 3 files read")


def test_a_partial_save_with_nothing_read_is_refused(repo):
    code, data = save(repo, "comments", {**JUDGED, "covered": []}, "--partial", "large repo")
    assert (code, data["error"]["code"]) == (1, "invalid_report") and "chunks 1, 2 are not stored" in data["error"]["message"]


def test_collect_names_the_draft_path_and_creates_its_folder(repo):
    data = run_cli(repo, "audit", "collect", "comments")[1]
    assert data["draft"] == ".factory/audit/drafts/comments.json" and (repo / ".factory/audit/drafts").is_dir()


def test_next_walks_the_chunks_the_draft_has_not_covered(repo):
    first = run_cli(repo, "audit", "next", "comments")[1]
    assert (first["chunk"], first["files"], first["chunks_left"], first["done"]) == (1, ["lib/a.py", "lib/b.py"], 2, False)
    write_draft(repo, "comments", {"covered": covered(repo, ["lib/a.py", "lib/b.py"])})
    second = run_cli(repo, "audit", "next", "comments")[1]
    assert (second["chunk"], second["files"], second["uncovered"]) == (2, ["web/c.js"], 1)
    write_draft(repo, "comments", {"covered": covered(repo, ALL)})
    assert run_cli(repo, "audit", "next", "comments")[1]["done"] is True


def test_a_save_removes_the_draft_so_the_next_audit_starts_at_chunk_one(repo):
    assert save(repo, "comments", {**JUDGED, "covered": covered(repo, ALL)})[0] == 0
    assert not (repo / ".factory/audit/drafts/comments.json").exists()
    assert run_cli(repo, "audit", "next", "comments")[1]["chunk"] == 1


def test_files_over_the_size_limit_are_recorded_not_dropped(tmp_path):
    root = make_repo(tmp_path / "big", {**REPO, "lib/huge.py": "x = 1\n" * 200_000})
    code, data = save(root, "comments", {**JUDGED, "covered": covered(root, ALL)})
    assert (code, data["skipped_large"]) == (0, ["lib/huge.py"])
    assert run_cli(root, "audit", "show", "comments")[1]["reports"]["comments"]["skipped_large"] == 1


def test_next_refuses_a_kind_without_scope(repo):
    code, data, _ = run_cli(repo, "audit", "next", "deadcode")
    assert (code, data["error"]["code"]) == (1, "no_scope")


@pytest.mark.parametrize("kind, needle", [
    ("comments", "code_only_suppression"), ("comments", "covered"), ("docs", "dead_anchor"),
    ("deadcode", "unreferenced"), ("setup", "ci_local_mismatch"), ("apply", "factory:start"),
])
def test_guide_prints_the_rules_for_a_kind(repo, kind, needle):
    code, data, raw = run_cli(repo, "audit", "guide", kind)
    assert code == 0 and needle in data["guide"], raw


def test_guide_for_comments_leaves_out_other_kinds_reading_rules(repo):
    text = run_cli(repo, "audit", "guide", "comments")[1]["guide"]
    assert "## comments" in text and "## deadcode" not in text and "## docs and instructions" not in text


def test_guide_refuses_an_unknown_kind(repo):
    assert run_cli(repo, "audit", "guide", "bogus")[1]["error"]["code"] == "invalid_kind"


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
