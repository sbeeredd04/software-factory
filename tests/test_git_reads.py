"""One reading of the branch list per comparison, fresh for the next one."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from conftest import PLUGIN, git
from factory_cli import unmerged
from factory_cli.common import Context, FactoryError, state_home
from test_authority import grant


def test_one_branch_listing_per_comparison(project: Path):
    ctx = Context(project, PLUGIN)
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-qc", "work")
    record = {"ticket": "one", "branch": "work", "base_sha": base, "phase": "integrate"}
    for compare in (lambda: unmerged.shared(ctx), lambda: unmerged.own_start(ctx, record), lambda: unmerged.work(ctx, record)):
        with patch.object(subprocess, "run", wraps=subprocess.run) as run:
            assert compare()
        commands = [call.args[0] for call in run.call_args_list]
        assert sum("for-each-ref" in args for args in commands) == 1
        assert sum("remote" in args for args in commands) == 1
        assert all("rev-list" not in args for args in commands)  # no other tickets


def test_linked_lane_tracks_new_commits_and_branch_switches(project: Path, tmp_path: Path):
    (project / ".factory").mkdir()
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "work", str(lane))
    ctx = Context(lane, PLUGIN, state_home(lane))
    assert ctx.lane
    base = git(project, "rev-parse", "HEAD")
    record = {"ticket": "one", "branch": "work", "base_sha": base}
    assert unmerged.own_start(ctx, record) == base
    git(project, "commit", "--allow-empty", "-qm", "land work on main")
    newer = git(project, "rev-parse", "HEAD")
    assert unmerged.shared(ctx) == ("main", newer)
    assert unmerged.own_start(ctx, record) == base  # still behind
    git(lane, "merge", "--ff-only", "-q", "main")
    assert unmerged.own_start(ctx, record) == newer
    git(lane, "switch", "-q", "--detach")
    assert unmerged.own_start(ctx, record) == base
    assert unmerged.own_start(ctx, record, "work") == newer


def test_shared_rereads_authority_and_remote_selection(project: Path):
    ctx = Context(project, PLUGIN)
    (project / ".factory").mkdir()
    git(project, "branch", "release")
    base = git(project, "rev-parse", "HEAD")
    assert unmerged.into(ctx) == ("main", base)
    git(project, "remote", "add", "upstream", str(project.parent / "local.git"))
    git(project, "update-ref", "refs/remotes/upstream/main", base)
    grant(project, '[run]\nintegration_branch = "release"\n')
    assert unmerged.into(ctx) == ("release", base)
    grant(project, "[invalid")
    with pytest.raises(FactoryError) as error:
        unmerged.into(ctx)
    assert error.value.code == "corrupt_grants"
    grant(project, "")
    git(project, "commit", "--allow-empty", "-qm", "another commit")
    newest = git(project, "rev-parse", "HEAD")
    git(project, "update-ref", "refs/remotes/upstream/main", newest)
    git(project, "switch", "-q", "release")
    git(project, "branch", "-f", "main", base)
    assert unmerged.into(ctx) == ("main", newest)
    git(project, "remote", "add", "origin", str(project.parent / "other.git"))
    assert unmerged.into(ctx) == ("main", base)
