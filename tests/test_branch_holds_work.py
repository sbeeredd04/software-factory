"""The branch a report names holds the verified work: verify and seal run on the run's own branch only, seal wants the
work committed there, and begin does not take another open run's loose edits along."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import git
from test_lean import ASK, SESSION, TICKET, begin, setup_committed
from test_seal_completes import built, history, seal, verify


def begin_next(cli, project: Path):
    return cli(project, "begin", "t2", "--session", SESSION, "--ask", "Fix the other greeting.")[:2]


def refusal(result: tuple) -> tuple[int, str]:
    code, data = result
    return code, (data.get("error") or {}).get("code")


def test_verify_refuses_a_run_whose_branch_is_not_checked_out(cli, project: Path):
    """The tree is another run's, so nothing is judged and the run does not move."""
    built(cli, project)
    assert begin_next(cli, project)[1]["branch"] == "factory/t2"
    before = history(project)
    code, data = verify(cli, project)
    assert (code, data["error"]["code"]) == (1, "wrong_branch") and "git switch factory/t1" in data["error"]["message"]
    assert history(project) == before


def test_a_runs_branch_that_is_gone_is_not_what_the_refusal_sends_to(cli, project: Path):
    """After a rename git switch fails. verify says that the branch is gone and names a step that works; begin does not
    report the run open on that branch, nor take a --branch it would not follow."""
    built(cli, project)
    git(project, "branch", "-m", "feat/new-value")
    code, data = verify(cli, project)
    assert (code, data["error"]["code"]) == (1, "wrong_branch") and "git switch -c factory/t1," in data["error"]["message"]
    assert refusal(begin(cli, project)[:2]) == (1, "wrong_branch")
    assert refusal(begin(cli, project, "--branch", "feat/new-value")[:2]) == (1, "invalid_branch")
    git(project, "switch", "-q", "-c", "factory/t1")
    assert begin(cli, project)[1]["branch"] == "factory/t1" and verify(cli, project)[1]["verdict"] == "pass"


def taken_along(cli, project: Path) -> None:
    """t1 with a frozen example, and t2 begun on its branch: a commit of everything there takes t1's ticket, which no
    commit of its own holds yet, out of the tree of factory/t1."""
    built(cli, project)
    assert begin_next(cli, project)[1]["branch"] == "factory/t2"
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "fix: the other greeting")


def test_begin_does_not_take_up_a_run_whose_ticket_is_on_another_branch(cli, project: Path):
    """The lane is read from the ticket and the frozen examples bind through it: begin says which branch holds it and
    guesses no lane from an empty ask. verify judges no run by less either."""
    taken_along(cli, project)
    code, data, _ = cli(project, "begin", TICKET, "--session", SESSION)
    assert (code, data["error"]["code"]) == (1, "ticket_missing") and "branch factory/t2 holds it" in data["error"]["message"]
    assert git(project, "branch", "--show-current") == "factory/t1" and refusal(verify(cli, project)) == (1, "ticket_missing")
    git(project, "restore", "--source", "factory/t2", "--", ".factory/tickets/t1")
    code, data, _ = cli(project, "begin", TICKET, "--session", SESSION)
    assert (code, data["phase"]) == (0, "build") and verify(cli, project)[1]["verdict"] == "pass"


def test_a_run_whose_ticket_no_branch_holds_needs_the_ask_again(cli, project: Path):
    built(cli, project)
    shutil.rmtree(project / ".factory" / "tickets" / TICKET)
    assert cli(project, "begin", TICKET, "--session", SESSION)[1]["error"]["code"] == "invalid_ask"
    code, data, _ = cli(project, "begin", TICKET, "--session", SESSION, "--ask", ASK)
    assert (code, data["created_ticket"], data["lane"]) == (0, True, "fast")


def test_seal_refuses_a_run_whose_branch_is_not_checked_out(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["verdict"] == "pass"
    git(project, "switch", "-q", "-c", "elsewhere")
    assert refusal(seal(cli, project)) == (1, "wrong_branch")
    git(project, "switch", "-q", f"factory/{TICKET}")
    assert seal(cli, project)[1]["phase"] == "done"


def test_seal_preserves_staged_and_untracked_work_without_assigning_ownership(cli, project: Path):
    built(cli, project)
    (project / "draft one.txt").write_text("staged notes\n", encoding="utf-8")
    git(project, "add", "draft one.txt")
    names = [f"private-{i}.txt" for i in range(4)] + ["name\n\x1b[31m.txt"]
    for name in names:
        (project / name).write_text("unsent notes\n", encoding="utf-8")
    status = ("status", "--porcelain", "-z", "--", "draft one.txt", *names)
    before = git(project, *status)
    assert verify(cli, project)[1]["verdict"] == "pass"
    code, data = seal(cli, project)
    assert (code, data["error"]["code"]) == (1, "uncommitted")
    message = data["error"]["message"]
    assert all(part in message for part in ('"draft one.txt"', r'name\n\u001b', "1 more"))
    assert all(part in message for part in ("only authorized", "Preserve unrelated", "verify", "clean checkout"))
    assert not any(part in message for part in ("\x1b", "\n", "unsent notes", "staged notes"))
    assert git(project, *status) == before
    assert git(project, "show", ":draft one.txt").strip() == "staged notes"


def test_seal_refuses_verified_work_that_no_commit_holds(cli, project: Path):
    """A file the commit forgot passed verify in the tree, and the branch does not have it."""
    built(cli, project)
    (project / "helper.txt").write_text("needed\n", encoding="utf-8")
    assert verify(cli, project)[1]["verdict"] == "pass"
    code, data = seal(cli, project)
    assert (code, data["error"]["code"]) == (1, "uncommitted") and "helper.txt" in data["error"]["message"]
    git(project, "add", "helper.txt")
    git(project, "commit", "-q", "-m", "feat: the helper")
    assert seal(cli, project)[1]["phase"] == "done"


def test_byte_code_that_the_project_does_not_ignore_is_no_uncommitted_work(cli, project: Path):
    built(cli, project)
    (project / "__pycache__").mkdir()
    code = project / "__pycache__" / "value.cpython-313.pyc"
    code.write_bytes(b"\x00")
    assert verify(cli, project)[1]["verdict"] == "pass"
    code.write_bytes(b"\x01")  # a reviewer ran the tests: the patch is still the one that passed
    assert seal(cli, project)[1]["phase"] == "done"


def test_begin_does_not_carry_the_loose_edits_of_an_open_run_into_the_next(cli, project: Path):
    """Else the next ticket passes on work that was done, and never verified, for the first."""
    built(cli, project)
    (project / "value.txt").write_text("newer\n", encoding="utf-8")
    (project / "more.txt").write_text("new\n", encoding="utf-8")
    code, data = begin_next(cli, project)
    assert (code, data["error"]["code"]) == (1, "uncommitted")
    assert "value.txt" in data["error"]["message"] and "more.txt" in data["error"]["message"]
    assert git(project, "branch", "--show-current") == "factory/t1" and not (project / ".factory/runs/t2.json").exists()


@pytest.mark.parametrize("sealed", [False, True])
def test_begin_does_not_carry_loose_edits_off_a_verified_runs_branch_either(cli, project: Path, sealed: bool):
    """A pass commits nothing, so the loose file may be the work that passed: taken along it would earn the next ticket its
    pass and be lost to its own. After the seal nothing tells whose it is, so begin asks there too."""
    built(cli, project)
    if sealed:
        assert verify(cli, project)[1]["verdict"] == "pass" and seal(cli, project)[1]["phase"] == "done"
    (project / "more.txt").write_text("new\n", encoding="utf-8")
    assert sealed or verify(cli, project)[1]["verdict"] == "pass"
    code, data = begin_next(cli, project)
    assert (code, data["error"]["code"]) == (1, "uncommitted") and "more.txt" in data["error"]["message"]
    assert git(project, "branch", "--show-current") == "factory/t1" and not (project / ".factory/runs/t2.json").exists()


def test_begin_does_not_carry_loose_edits_off_a_detached_head_at_a_runs_commit(cli, project: Path):
    """No branch is checked out there, and the tree is that run's all the same."""
    built(cli, project)
    git(project, "switch", "-q", "--detach")
    (project / "more.txt").write_text("new\n", encoding="utf-8")
    assert refusal(begin_next(cli, project)) == (1, "uncommitted")


def test_byte_code_on_an_open_runs_branch_does_not_stop_the_next_begin(cli, project: Path):
    built(cli, project)
    (project / "__pycache__").mkdir()
    (project / "__pycache__" / "value.cpython-313.pyc").write_bytes(b"\x00")
    assert begin_next(cli, project)[0] == 0


def test_begin_leaves_the_users_own_files_in_the_tree(cli, project: Path):
    """Loose files stop begin only on the branch of another run."""
    setup_committed(cli, project)
    (project / "notes.txt").write_text("mine\n", encoding="utf-8")
    assert begin(cli, project)[0] == 0
    assert (project / "notes.txt").is_file()
