"""Drops of TODO and suppression candidates need a quoted reason; covered entries must match the files."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_cli
from dynrepos import covered, make_repo
from factory_cli import audit_verify
from test_audit_judge import save

SOURCE = (
    "# the vendored stubs lack Context\n"     # 1
    "import decimal  # type: ignore[attr-defined]\n"  # 2
    "import os  # noqa: E402\n"               # 3
    "x = 1\n"                                 # 4
    "y = 2\n"                                 # 5
    "z = 3\n"                                 # 6
    "# see ENG-12 for the plan\n"             # 7
    "w = 4\n"                                 # 8
    "# TODO split this module\n"              # 9
    "v = 5  # eslint-disable-line react/no-danger\n"  # 10
)


@pytest.fixture
def repo(tmp_path) -> Path:
    return make_repo(tmp_path / "verify", {"lib/m.py": SOURCE})


def problem(repo: Path, line: int, rule: str, quote: object) -> str | None:
    return audit_verify.drop_problem(repo, {"path": "lib/m.py", "line": line, "rule": rule}, quote, {})


@pytest.mark.parametrize("line, rule, quote", [
    (3, "code_only_suppression", "the vendored stubs lack Context"),
    (9, "todo_no_ticket", "see ENG-12 for the plan"),
])
def test_a_drop_that_quotes_a_nearby_reason_holds(repo, line, rule, quote):
    assert problem(repo, line, rule, quote) is None


@pytest.mark.parametrize("line, rule, quote, why", [
    (3, "code_only_suppression", "noqa: E402", "not a reason"),
    (2, "code_only_suppression", "type: ignore[attr-defined]", "not a reason"),
    (10, "bare_suppression", "eslint-disable-line react/no-danger", "not a reason"),
    (3, "code_only_suppression", None, "needs quote"),
    (6, "code_only_suppression", "the vendored stubs lack Context", "not on"),
    (9, "todo_no_ticket", "TODO split this module", "ticket"),
    (3, "code_only_suppression", "a reason that is not in the file", "not on"),
])
def test_a_drop_without_a_quoted_reason_does_not_hold(repo, line, rule, quote, why):
    assert why in problem(repo, line, rule, quote)


def test_a_refused_drop_stays_a_finding_in_the_saved_report(repo):
    ids = [c["id"] for c in run_cli(repo, "audit", "collect", "comments")[1]["candidates"]]
    noqa = "code_only_suppression:lib/m.py:3"
    dropped = [{"id": cid, "reason": "the code names the reason", "quote": "noqa: E402"} for cid in ids]
    code, data = save(repo, "comments", {"findings": [], "dropped": dropped, "covered": covered(repo, ["lib/m.py"])})
    assert code == 0 and data["candidates"]["drops_refused"] == len(ids) and noqa in [d["id"] for d in data["drops_refused"]]
    report = (repo / ".factory/audit/comments.json").read_text(encoding="utf-8")
    assert noqa in report and "drop_refused" in report


def test_matching_covered_entries_hold(repo):
    assert audit_verify.covered_problems(repo, covered(repo, ["lib/m.py"])) == []


@pytest.mark.parametrize("entry, why", [
    ({"path": "lib/m.py", "lines": 9, "last": "v = 5  # eslint-disable-line react/no-danger"}, "has 10 lines"),
    ({"path": "lib/m.py", "lines": 10, "last": "# TODO split this module"}, "last does not match"),
    ("lib/m.py", "needs path, lines"),
    ({"path": "lib/gone.py", "lines": 1, "last": "x"}, "not a readable file"),
])
def test_covered_entries_that_do_not_match_are_refused(repo, entry, why):
    assert why in audit_verify.covered_problems(repo, [entry])[0]


def test_a_save_with_a_false_covered_entry_is_refused(repo):
    entry = {"path": "lib/m.py", "lines": 85, "last": "z = 3"}
    ids = [c["id"] for c in run_cli(repo, "audit", "collect", "comments")[1]["candidates"]]
    code, data = save(repo, "comments", {"findings": [], "dropped": [{"ids": ids, "reason": "r"}], "covered": [entry]})
    assert (code, data["error"]["code"]) == (1, "invalid_report") and "has 10 lines" in data["error"]["message"]
