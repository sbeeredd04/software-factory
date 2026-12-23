"""The branch a report names holds the verified work: verify and seal run on the run's own branch only, seal wants the
work committed there, and begin does not take another open run's loose edits along."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_lean import SESSION, TICKET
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


def test_seal_refuses_a_run_whose_branch_is_not_checked_out(cli, project: Path):
    built(cli, project)
    assert verify(cli, project)[1]["verdict"] == "pass"
    git(project, "switch", "-q", "-c", "elsewhere")
    assert refusal(seal(cli, project)) == (1, "wrong_branch")
    git(project, "switch", "-q", f"factory/{TICKET}")
    assert seal(cli, project)[1]["phase"] == "done"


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
    (project / "__pycache__" / "value.cpython-313.pyc").write_bytes(b"\x00")
    assert verify(cli, project)[1]["verdict"] == "pass"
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


def test_byte_code_on_an_open_runs_branch_does_not_stop_the_next_begin(cli, project: Path):
    built(cli, project)
    (project / "__pycache__").mkdir()
    (project / "__pycache__" / "value.cpython-313.pyc").write_bytes(b"\x00")
    assert begin_next(cli, project)[0] == 0


def test_begin_leaves_the_users_own_files_in_the_tree(cli, project: Path):
    """Loose files stop begin only on the branch of another run."""
    from test_lean import begin, setup_committed
    setup_committed(cli, project)
    (project / "notes.txt").write_text("mine\n", encoding="utf-8")
    assert begin(cli, project)[0] == 0
    assert (project / "notes.txt").is_file()
