"""Which branches a git command moves, read from git's own grammar in one place (follow.moved, ARCHITECTURE.md AD-11).

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from conftest import PLUGIN, git

from factory_cli import guard
from factory_cli.common import Context
from factory_cli.follow import AS_IS, moved
from test_land import integration

INTO_DEV = [
    "git rebase factory/t1 dev", "git rebase -q --onto main factory/t1 dev", "git rebase -X theirs factory/t1 dev", "git rebase --root dev",
    "git pull origin factory/t1:dev", "git pull --rebase origin +refs/heads/factory/t1:refs/heads/dev", "git fetch origin factory/t1:dev",
    "git fetch --depth 1 origin factory/t1:dev", "git fetch . factory/t1:dev", "git fetch origin '+refs/heads/*:refs/heads/*'",
    "git push origin factory/t1:dev", "git push origin :dev", "git push . HEAD:dev", "git push --all",
    "git branch -f dev factory/t1", "git branch -qf dev factory/t1", "git branch -D x dev", "git branch -M dev", "git branch -m dev old",
    "git branch -C factory/t1 dev", "git switch -C dev factory/t1", "git switch -Cdev", "git switch --force-create=dev factory/t1",
    "git checkout -qB dev factory/t1", "git worktree add -B dev ../x factory/t1", "git worktree add ../x -Bdev",
    "git update-ref refs/heads/dev factory/t1", "git update-ref -m why refs/heads/dev factory/t1", "git update-ref --stdin",
    "git switch dev && git merge factory/t1", "git rebase main dev && git commit -m x", "cd . && if true; then git rebase factory/t1 dev; fi",
]
BESIDE_DEV = [
    "git rebase dev", "git rebase dev factory/t1", "git rebase --onto dev main", "git rebase -x 'make test' dev", "git rebase -i origin/dev",
    "git pull origin dev", "git pull --rebase origin dev", "git fetch origin dev", "git fetch origin dev:refs/remotes/origin/dev",
    "git fetch origin '+refs/heads/*:refs/remotes/origin/*'", "git fetch --all", "git merge dev", "git merge origin/dev",
    "git push origin factory/t1", "git push -u origin HEAD", "git push origin @", "git reset --hard dev", "git commit -m dev", "git branch -f factory/t2 dev",
    "git branch -c dev factory/t2", "git branch -d factory/t2", "git branch -u origin/dev", "git branch --contains dev", "git switch -C factory/t1 dev",
    "git checkout -B factory/t1 dev", "git worktree add -b factory/t2 ../x dev", "git update-ref refs/heads/factory/t2 dev", "git log dev..HEAD",
]


def decision(project: Path, command: str) -> str | None:
    return guard.bash_decision(Context(project=project, plugin_root=PLUGIN), command, project)


@pytest.fixture
def alone(cli, project: Path, monkeypatch) -> Path:
    """An unattended session on its run's own branch, factory/t1, beside the integration branch dev."""
    integration(cli, project)
    git(project, "switch", "-q", "-c", "factory/t1")
    monkeypatch.setenv("FACTORY_UNATTENDED", "1")
    return project


def test_unattended_no_form_of_a_command_moves_the_integration_branch(alone: Path):
    """Neither the branch argument of a rebase, nor the refspec of a pull, nor any name that is forced."""
    assert [command for command in INTO_DEV if "only factory land" not in (decision(alone, command) or "")] == []


def test_unattended_the_run_works_from_the_integration_branch(alone: Path):
    """Naming dev as the start, the upstream or the source moves only the run's own branch, or none."""
    assert [command for command in BESIDE_DEV if decision(alone, command)] == []


def test_unattended_on_the_integration_branch_only_what_moves_another_one_passes(alone: Path):
    git(alone, "switch", "-q", "dev")
    for command in ("git rebase factory/t1", "git pull", "git push", "git push origin HEAD", "git update-ref HEAD factory/t1", "git branch -M old"):
        assert "only factory land" in (decision(alone, command) or ""), command
    for command in ("git rebase dev factory/t1", "git rebase dev factory/t1 && git commit -m x", "git fetch origin", "git push origin factory/t1"):
        assert decision(alone, command) is None, command


def test_unattended_from_a_lane_and_a_subfolder(alone: Path):
    lane = alone.parent / "a lane"
    git(alone, "worktree", "add", "-q", "-b", "factory/t2", str(lane), "dev")
    (lane / "pkg").mkdir()
    for command in (f"cd '{lane}/pkg' && git rebase factory/t2 dev", f"git -C '{lane}' pull origin factory/t2:dev"):
        assert "only factory land" in (decision(alone, command) or ""), command
    assert decision(alone, f"cd '{lane}/pkg' && git rebase dev && git commit -m x") is None


@pytest.mark.parametrize(("branch", "free"), [("factory/t1", True), ("dev", False)])
def test_unattended_a_rebase_that_met_a_conflict_can_be_ended(alone: Path, branch: str, free: bool):
    """HEAD stands on no branch then; git keeps the name of the one it will move."""
    for name, text in (("dev", "a"), ("factory/t1", "b")):
        git(alone, "switch", "-q", name)
        (alone / "a.txt").write_text(text, encoding="utf-8")
        git(alone, "commit", "-q", "-am", text)
    with pytest.raises(subprocess.CalledProcessError):
        git(alone, "rebase", "dev" if free else "factory/t1", branch)
    for command in ("git add a.txt && GIT_EDITOR=true git rebase --continue", "git rebase --abort", "cd . && git rebase --skip"):
        assert (decision(alone, command) is None) is free, command
    git(alone, "rebase", "--abort")
    git(alone, "switch", "-q", "--detach", "dev")
    assert decision(alone, "git merge factory/t1")  # on no branch at all: the guard cannot tell, and stays careful


def test_a_person_may_move_any_branch_but_commit_and_push_none_on_the_trunk(project: Path):
    """The rule for the default branch is about commits and pushes; it asks the same question for the name."""
    git(project, "switch", "-q", "-c", "fix/x")
    for command in ("git rebase origin/main main", "git pull origin main:main", "git branch -f main origin/main", "git switch main && git pull",
                    "git rebase main fix/x && git commit -m x && git push origin @"):
        assert decision(project, command) is None, command
    for command in ("git rebase origin/main main && git commit -m x", "git push origin fix/x:main", "git push origin :main", "git push --mirror"):
        assert "'main'" in (decision(project, command) or ""), command


def test_moved_names_what_git_would_move(project: Path):
    def names(command: str) -> set[str | None]:
        sub, *args = command.split()
        return moved((sub, args, project), AS_IS)

    assert names("rebase --onto a b c") == {"c"} and names("rebase b") == {"main"}
    assert names("pull origin a:b c") == {"main", "b"} and names("fetch origin a c") == set()
    assert names("branch -m old new") == {"old", "new"} and names("branch -c old new") == {"new"} and names("branch x") == set()
    assert names("push origin a:b +c") == {"b", "c"} and names("status") == set()
