"""One reading of the branch list per comparison, fresh for the next one."""

from __future__ import annotations

import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest
from conftest import PLUGIN, git
from factory_cli import binding, common, unmerged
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


def test_main_checkout_needs_one_git_read_including_the_project_prefix(project: Path):
    git(project, "worktree", "add", "-q", "--detach", str(project.parent / "other"))
    with patch.object(common, "_git_out", wraps=common._git_out) as query:
        assert state_home(project) == project
        assert common.folder(project) == ""
    assert query.call_count == 1


def test_linked_folder_keeps_its_prefix_and_rechecks_shared_state(project: Path, cli):
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "--detach", str(lane))
    app = lane / "app"
    app.mkdir()
    with patch.object(common, "_git_out", wraps=common._git_out) as query:
        assert state_home(app) == app
        assert common.folder(app) == "app/"
        (project / "app").mkdir()
        assert cli(project / "app", "setup", "--portable")[0] == 0
        assert state_home(app) == (project / "app").resolve()
    assert sum("--show-prefix" in c.args for c in query.call_args_list) == 1


def test_a_git_directory_symlink_does_not_establish_the_main_checkout(project: Path, cli):
    assert cli(project, "setup", "--portable")[0] == 0
    alias = project.parent / "alias"
    alias.mkdir()
    (alias / ".git").symlink_to(project / ".git", target_is_directory=True)
    assert state_home(alias) == project.resolve()


def test_a_custom_work_tree_can_give_the_listed_root_a_prefix(project: Path, monkeypatch):
    monkeypatch.setenv("GIT_WORK_TREE", str(project.parent))
    assert state_home(project) == project
    assert common.folder(project) == f"{project.name}/"


def test_a_failed_combined_read_falls_back_to_the_original_queries(project: Path, cli):
    assert cli(project, "setup", "--portable")[0] == 0
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "--detach", str(lane))
    real = common._git_out

    def partial(root, *args):
        return None if "--absolute-git-dir" in args else real(root, *args)

    with patch.object(common, "_git_out", side_effect=partial):
        assert state_home(lane) == project.resolve()


def test_an_unchanged_fork_compares_trees_even_after_a_revert(project: Path):
    ctx = Context(project, PLUGIN)
    base = git(project, "rev-parse", "HEAD")
    (project / "invoice").write_text("revised\n")
    git(project, "add", "invoice")
    git(project, "commit", "-qm", "add invoice")
    changed = git(project, "rev-parse", "HEAD")
    git(project, "revert", "--no-edit", "HEAD")
    reverted = git(project, "rev-parse", "HEAD")
    with patch.object(unmerged, "_git", wraps=unmerged._git) as read:
        assert not unmerged.merged(ctx, base, changed)
        assert unmerged.merged(ctx, base, reverted)
        assert not any(c.args[1] in ("log", "merge-tree") for c in read.call_args_list)


def _unsealed(project: Path, branch: str) -> dict:
    base = git(project, "rev-parse", "main")
    git(project, "switch", "-qc", branch, "main")
    (project / branch).write_text("new\n")
    git(project, "add", branch)
    git(project, "commit", "-qm", branch)
    proof = binding.bind(project, base, git(project, "rev-parse", "HEAD"))
    return {"ticket": branch, "branch": branch, "base_sha": base, "phase": "integrate",
            "history": [{"event": "verdict", "detail": {"verdict": "pass", "binding": proof}}]}


def test_only_related_runs_need_patch_comparisons(project: Path):
    ctx = Context(project, PLUGIN)
    other = _unsealed(project, "other")
    (project / "other").write_text("unverified\n")
    git(project, "commit", "-qam", "advance the unrelated branch")
    kept = _unsealed(project, "kept")
    with patch.object(unmerged.runs, "list_runs", return_value=[other, kept]), patch.object(binding, "check", wraps=binding.check) as check:
        assert unmerged.held(ctx, "fresh", "main") == []
        check.assert_not_called()
        assert unmerged.held(ctx, "fresh", "HEAD") == [{"ticket": "kept", "branch": "kept"}]
        assert [call.args[1]["ticket"] for call in check.call_args_list] == ["kept"]


def test_ancestry_cannot_override_a_matching_tip_or_a_changed_lock(project: Path):
    ctx = Context(project, PLUGIN)
    record = _unsealed(project, "prior")
    proof = binding.latest(record)
    proof["lock"] = "original"
    with patch.object(unmerged.runs, "list_runs", return_value=[record]):
        git(project, "commit", "--allow-empty", "-qm", "same verified patch on a later tip")
        assert unmerged.held(ctx, "fresh", proof["head"]) == []
        (project / "prior").write_text("new  \n")
        git(project, "commit", "-qam", "unverified whitespace")
        assert unmerged.held(ctx, "fresh", proof["head"]) == [{"ticket": "prior", "branch": "prior"}]
        record["history"].append({"event": "frozen", "detail": {"lock": "replacement"}})
        assert unmerged.held(ctx, "fresh", proof["head"]) == []


def test_a_later_squash_needs_a_matching_unsealed_patch(project: Path):
    ctx = Context(project, PLUGIN)
    record = _unsealed(project, "upper")
    lower = git(project, "rev-parse", "HEAD")
    (project / "upper").write_text("revised\n")
    git(project, "commit", "-qam", "upper revises lower")
    head = git(project, "rev-parse", "HEAD")
    proof = binding.latest(record)
    proof.update(binding.bind(project, lower, head))
    record["base_sha"] = lower
    git(project, "switch", "-q", "main")
    git(project, "merge", "-q", "--squash", "upper")
    git(project, "commit", "-qm", "squash the stack")
    with patch.object(unmerged.runs, "list_runs", return_value=[record]):
        assert not unmerged.merged(ctx, "main", lower)
        assert unmerged.has(ctx, "main", lower)
        git(project, "branch", "-D", "upper")
        proof["head"] = head[:40] if len(head) == 64 else head[:12]
        assert unmerged.has(ctx, "main", lower)
        proof["head"] = head
        proof["diff_sha256"] = "wrong"
        assert not unmerged.has(ctx, "main", lower)


def test_a_chain_compares_each_commit_once_and_rechecks_it_after_integration(project: Path):
    ctx = Context(project, PLUGIN)
    base = git(project, "rev-parse", "main")
    git(project, "switch", "-qc", "shipping")
    records = []
    for key in ("order", "label", "post"):
        (project / key).write_text("added\n")
        git(project, "add", key)
        git(project, "commit", "-qm", key)
        head = git(project, "rev-parse", "HEAD")
        git(project, "branch", f"work/{key}", head)
        records.append({"ticket": key, "branch": f"work/{key}", "phase": "done",
                        "history": [{"event": "report", "detail": {"head": head}}]})
    with patch.object(unmerged.runs, "list_runs", return_value=records), patch.object(
        unmerged, "merged", wraps=unmerged.merged
    ) as check:
        assert [r["ticket"] for r in unmerged.held(ctx, "next", head)] == ["order", "label", "post"]
        pairs = [c.args[1:] for c in check.call_args_list]
        assert len(pairs) == len(set(pairs)) == 3
        git(project, "branch", "-f", "main", "work/label")
        assert [r["ticket"] for r in unmerged.held(ctx, "next", head)] == ["post"]
        git(project, "branch", "-f", "main", base)
        check.reset_mock()
        assert len(unmerged.held(ctx, "next", head)) == 3
        assert check.call_count == 3
