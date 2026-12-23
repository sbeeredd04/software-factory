"""The guard judges a commit, a merge or a push by the branch it will find, not by the one checked out before the command.

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_authority_grants import guard

ALONE = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "s"}


@pytest.fixture
def topic(project: Path) -> Path:
    """On factory/t1, beside main and a branch whose name is also a folder's, feat/x."""
    (project / "feat").mkdir()
    (project / "feat" / "a.py").write_text("x = 1\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "feat")
    git(project, "branch", "feat/x")
    git(project, "switch", "-q", "-c", "factory/t1")
    return project


@pytest.mark.parametrize("command", [
    "git switch main && git commit -m x", "git switch main && git push", "git checkout -q main && git pull && git push origin HEAD",
    "git switch main 2>/dev/null && git commit -m x", "git switch main; git commit -m x", "git switch main\ngit commit -m x",
    "git switch main &&\n  git commit -m x", "git checkout main \\\n  && git commit -m x", "bash -c 'git switch main' && git commit -m x",
    "(git switch main); git commit -m x", "git -C . switch main && cd feat && git commit -m x", "git switch - && git commit -m x",
    "git switch main || git switch feat/x && git commit -m x", "git switch -C main && git commit -m x"])
def test_a_commit_behind_a_switch_to_the_trunk_is_denied(cli, topic: Path, command: str):
    assert "'main'" in (guard(cli, topic, command) or "")


@pytest.mark.parametrize("command", [
    "git switch -c fix/x && git add -A && git commit -m x && git push", "git checkout -b fix/x && git commit -m x",
    "git switch -cfix/x && git commit -m x", "git checkout factory/t1 && git commit -m x", "git switch -q feat/x && git commit -m ''",
    "git switch factory/t1 || git switch -c factory/t1 && git commit -m x", "git switch feat/x && (cd feat && git commit -m x)"])
def test_the_one_line_the_deny_reason_advises_is_allowed(cli, topic: Path, command: str):
    git(topic, "switch", "-q", "main")
    assert guard(cli, topic, command) is None


@pytest.mark.parametrize("command", [
    "git switch nosuch; git commit -m x", "git switch -c fix/x | tail -1 && git commit -m x",  # the switch may have failed
    "git checkout feat && git commit -m x", "git checkout feat/x -- feat/a.py && git commit -m x",  # files, no branch
    "git checkout -- feat && git commit -m x", "git switch $BRANCH && git commit -m x",  # nobody can read the target
    "git -C ../other switch fix/x && git commit -m x", "(cd ../other && git switch fix/x) && git commit -m x"])  # another checkout
def test_a_switch_that_does_not_surely_leave_the_trunk_counts_for_nothing(cli, topic: Path, command: str):
    git(topic, "switch", "-q", "main")
    other = topic.parent / "other"
    other.mkdir()
    git(other, "init", "-q", "-b", "side")
    assert "'main'" in (guard(cli, topic, command) or "")


def test_there_and_back_again_is_no_commit_on_the_trunk(cli, topic: Path):
    assert guard(cli, topic, "git switch main && git fetch && git switch - && git commit -m x") is None
    assert guard(cli, topic, "git switch main && git fetch && git switch factory/t1 && git commit -m x") is None


@pytest.mark.parametrize("command", ["git switch main && git merge factory/t1", "git checkout main && git merge factory/t1 && git push",
                                     "git switch main && git reset --hard factory/t1", "git switch main && git push origin HEAD"])
def test_unattended_the_one_line_merge_is_denied(cli, topic: Path, command: str):
    assert cli(topic, "setup")[0] == 0
    assert "only a person merges" in (guard(cli, topic, command, env=ALONE) or "")
    assert guard(cli, topic, command.replace("main", "feat/x"), env=ALONE) is None


@pytest.mark.parametrize("command", ["git push 2>&1 | tail -3", "git push origin 2>/dev/null", "2>/dev/null git push"])
def test_a_redirection_is_no_branch_that_a_push_names(cli, project: Path, command: str):
    assert "'main'" in (guard(cli, project, command) or "")


def test_a_force_option_on_the_next_line_is_seen(cli, topic: Path):
    assert "without force" in (guard(cli, topic, "git push origin factory/t1 \\\n  --force") or "")
