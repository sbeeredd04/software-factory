"""Where the verified work of a ticket is (unmerged.work) and whether the shared branch holds it (unmerged.merged).

The work is the commit that passed, not what its branch points to now: a follow-up may have moved the branch on. The
shared branch holds it when merging it in changes nothing, whatever the commits are called there.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import unmerged
from factory_cli.common import Context
from test_overturned import write

LINES = "one\ntwo\nthree\nfour\nfive\nsix\n"


def ctx(project: Path) -> Context:
    return Context(project=project, plugin_root=PLUGIN)


def squashed(project: Path, branch: str, also: dict[str, str] | None = None) -> None:
    """main takes the branch as one commit of its own, with a difference when also names one."""
    git(project, "switch", "-q", "main")
    git(project, "merge", "-q", "--squash", branch)
    for name, text in (also or {}).items():
        (project / name).write_text(text, encoding="utf-8")
    git(project, "commit", "-qam", f"{branch} (#1)")


@pytest.fixture
def forked(project: Path) -> Path:
    """main with a file of six lines, and a branch t1 that changes the last of them and, in a second commit, adds a file."""
    write(project, {"f.txt": LINES})
    git(project, "switch", "-q", "-c", "t1")
    write(project, {"f.txt": LINES.replace("six", "SIX")})
    write(project, {"new.txt": "1\n"})
    return project


def test_a_squash_counts_though_the_shared_branch_changed_the_line_beside_it(forked: Path):
    """git merges the two cleanly; only the lines around the change differ, which a comparison of patches counts."""
    git(forked, "switch", "-q", "main")
    write(forked, {"f.txt": LINES.replace("four", "FOUR")})
    squashed(forked, "t1")
    write(forked, {"other.txt": "x\n"})
    assert unmerged.merged(ctx(forked), "main", "t1")


def test_a_squash_of_the_upper_ticket_counts_once_the_lower_one_is_squashed_too(forked: Path):
    """The upper branch holds the commits of both, and main holds each as one commit of its own."""
    git(forked, "switch", "-q", "-c", "t2")
    write(forked, {"two.txt": "2\n"})
    write(forked, {"test_two.txt": "2\n"})
    squashed(forked, "t1")
    assert not unmerged.merged(ctx(forked), "main", "t2")
    squashed(forked, "t2")
    assert unmerged.merged(ctx(forked), "main", "t2")


def test_a_squash_counts_after_the_shared_branch_went_on_in_the_same_lines(forked: Path):
    squashed(forked, "t1")
    write(forked, {"f.txt": LINES.replace("six", "6")})
    assert unmerged.merged(ctx(forked), "main", "t1")


def test_a_merge_that_changed_the_work_holds_something_else(forked: Path):
    squashed(forked, "t1", {"f.txt": LINES.replace("six", "SIX, as reviewed")})
    assert not unmerged.merged(ctx(forked), "main", "t1")
