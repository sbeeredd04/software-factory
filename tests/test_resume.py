"""Crash durability (DE7, DE8): a killed process leaves a readable record, a lane's edits are
checkpointed as a wip commit, and a new session is told where each of its runs stands.

FACTORY_FAULT plants a fault in the kernel's atomic write: `kill` SIGKILLs the process after
the temp file is written and before the rename, `enospc` raises a disk-full error there.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
from pathlib import Path

import pytest

from conftest import git
from test_authority import UNATTENDED
from test_land import integration, record, start

LATER = {"FACTORY_NOW": "2099-01-01T00:00:00Z"}


def lane_run(cli, project: Path) -> Path:
    integration(cli, project)
    return start(cli, project, "t1", "grep -qx new value.txt")


def test_a_process_killed_mid_write_leaves_the_old_record_and_the_step_can_be_redone(cli, project):
    lane = lane_run(cli, project)
    before = record(project, "t1")
    args = ("run", "advance", "t1", "parked", "--session", "t1", "--question", "q?")
    code, _data, _ = cli(lane, *args, env={"FACTORY_FAULT": "kill:runs/"})
    assert code == -signal.SIGKILL
    assert record(project, "t1") == before
    code, data, _ = cli(lane, *args)
    assert code == 0 and data["phase"] == "parked", data


def test_a_full_disk_fails_the_command_and_keeps_the_record(cli, project):
    lane = lane_run(cli, project)
    before = record(project, "t1")
    code, data, _ = cli(lane, "run", "advance", "t1", "parked", "--session", "t1", "--question", "q?",
                        env={"FACTORY_FAULT": "enospc:runs/"})
    assert code == 1 and data["error"]["code"] == "disk_full", data
    assert record(project, "t1") == before
    assert not list((project / ".factory" / "runs").glob(".*.tmp"))


def test_checkpoint_commits_the_lanes_edits_as_wip_and_logs_it(cli, project):
    lane = lane_run(cli, project)
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and data["committed"] is True, data
    assert git(lane, "log", "-1", "--format=%s").startswith("wip(t1): checkpoint")
    assert not [l for l in git(lane, "status", "--porcelain").splitlines() if ".factory/" not in l]
    assert record(project, "t1")["history"][-1]["event"] == "checkpoint"
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and data["committed"] is False, data


def session_start(cli, lane: Path, env: dict | None = None) -> str:
    event = {"session_id": "fresh", "cwd": str(lane), "hook_event_name": "SessionStart", "source": "resume"}
    code, data, _ = cli(lane, "status", "--hook", stdin=json.dumps(event), env=env)
    assert code == 0, data
    return data["hookSpecificOutput"]["additionalContext"]


def test_session_start_reinjects_the_run_a_lane_session_works_on(cli, project):
    lane = lane_run(cli, project)
    text = session_start(cli, lane)
    phase = record(project, "t1")["phase"]
    assert f"Resume run t1: phase {phase}, branch factory/t1" in text, text
    assert "attempts 0/" in text and "next:" in text, text
    late = session_start(cli, lane, env=LATER)
    assert "claim expired" in late and "factory run claim t1" in late, late
    assert "Resume run" not in session_start(cli, project)


def precompact(cli, lane: Path, env: dict | None = None) -> tuple[int, dict]:
    event = {"session_id": "s", "cwd": str(lane), "hook_event_name": "PreCompact", "trigger": "auto"}
    code, data, _ = cli(lane, "checkpoint", "--hook", stdin=json.dumps(event), env=env)
    return code, data


def test_precompact_checkpoints_only_unattended_and_always_leaves_the_note(cli, project):
    lane = lane_run(cli, project)
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    code, data = precompact(cli, lane)
    assert code == 0 and data["checkpoints"] == [] and "Resume run t1" in data["resume"], data
    head = git(lane, "rev-parse", "HEAD")
    code, data = precompact(cli, lane, env=UNATTENDED)
    assert code == 0 and data["checkpoints"][0]["committed"] is True, data
    assert git(lane, "rev-parse", "HEAD") != head


@pytest.mark.parametrize("deleted", [False, True])
def test_checkpoint_preserves_a_staged_version_before_hooks_and_on_retry(cli, project, deleted):
    lane = lane_run(cli, project)
    path = lane / "a.txt"
    if deleted:
        git(lane, "rm", "-q", "a.txt")
    else:
        path.write_text("staged\n")
        git(lane, "add", "a.txt")
    path.write_text("draft\n")
    (lane / "other.txt").write_text("untracked\n")
    head = git(lane, "rev-parse", "HEAD")
    index = git(lane, "ls-files", "--stage")
    hook = project / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\ntouch hook-ran\nexit 1\n")
    hook.chmod(0o755)

    code, data = precompact(cli, lane, env=UNATTENDED)
    assert code == 0 and "Resume run t1" in data["resume"], data
    assert git(lane, "ls-files", "--stage") == index
    assert data["checkpoints"][0]["skipped_partial"] is True
    path.write_text("later draft\n")
    os.utime(lane / "README.md", (1, 1))  # A normal git status would rewrite the index.
    index_path = lane / git(lane, "rev-parse", "--git-path", "index")
    original = index_path.read_bytes()
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and not data["committed"] and data["skipped_partial"], data
    assert index_path.read_bytes() == original
    assert not (lane / "hook-ran").exists()
    assert git(lane, "ls-files", "--stage") == index
    assert git(lane, "rev-parse", "HEAD") == head
    assert path.read_text() == "later draft\n"

    hook.unlink()
    git(lane, "add", "a.txt")
    code, data = precompact(cli, lane, env=UNATTENDED)
    assert code == 0 and data["checkpoints"][0]["committed"], data
    assert git(lane, "show", "HEAD:a.txt") == "later draft"
    assert git(lane, "show", "HEAD:other.txt") == "untracked"


def test_checkpoint_fails_closed_without_repeating_git_status_errors(project):
    from conftest import PLUGIN
    from factory_cli import common, resume

    (project / "draft.txt").write_text("keep this draft")
    git(project, "config", "status.showUntrackedFiles", "private-invalid-mode")
    run = {"ticket": "orders", "phase": "build", "branch": "main"}
    outcome = resume.checkpoint(common.Context(project, PLUGIN), run, project, None)
    assert not outcome["committed"] and "inspect" in outcome["error"]
    assert "private-invalid-mode" not in str(outcome)
    assert git(project, "ls-files", "draft.txt") == ""


def test_checkpoint_leaves_secret_files_out_of_the_commit_and_logs_them(cli, project):
    lane = lane_run(cli, project)
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    (lane / ".env").write_text("TOKEN=not-a-real-token\n", encoding="utf-8")
    (lane / ".env.example").write_text("TOKEN=\n", encoding="utf-8")
    (lane / "keys").mkdir()
    (lane / "keys" / "server.pem").write_text("not a key\n", encoding="utf-8")
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and data["committed"] is True and sorted(data["skipped_secret"]) == [".env", "keys/server.pem"], data
    assert git(lane, "show", "--name-only", "--format=", "HEAD").split() == [".env.example", "value.txt"]
    assert "?? .env" in git(lane, "status", "--porcelain")
    skipped = [e for e in record(project, "t1")["history"] if e["event"] == "checkpoint_skipped_secret"]
    assert skipped and sorted(skipped[-1]["detail"]["paths"]) == [".env", "keys/server.pem"], skipped


def test_checkpoint_queries_the_lanes_markers_together(project, tmp_path):
    from unittest.mock import patch

    from factory_cli import resume

    project = project.rename(tmp_path / "MERGE_HEAD\nlines")
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "orders", str(lane))
    with patch.object(subprocess, "run", wraps=subprocess.run) as invoked:
        assert resume._in_progress(lane) is None
    assert invoked.call_count == 1
    for name in resume.IN_PROGRESS:
        marker = lane / git(lane, "rev-parse", "--git-path", name)
        marker.touch()
        assert resume._in_progress(lane) == name
        assert resume._in_progress(project) is None
        marker.unlink()


@pytest.mark.parametrize("output", [None, b".git/MERGE_HEAD\n", b"unexpected\n" * 6])
def test_checkpoint_preserves_the_index_if_marker_lookup_fails(project, output):
    from unittest.mock import patch

    from conftest import PLUGIN
    from factory_cli import common, resume

    (project / "draft.txt").write_text("draft")
    head = git(project, "rev-parse", "HEAD")
    index = (project / ".git/index").read_bytes()
    run = {"ticket": "orders", "phase": "build", "branch": "main"}
    failed = (subprocess.CalledProcessError(1, ["git"], stderr=b"private details") if output is None
              else subprocess.CompletedProcess(["git"], 0, output, b"private details"))
    with patch.object(subprocess, "run", side_effect=[failed]) as invoked:
        outcome = resume.checkpoint(common.Context(project, PLUGIN), run, project, None)
    assert not outcome["committed"] and "inspect" in outcome["error"]
    assert "private details" not in str(outcome)
    assert invoked.call_count == 1
    assert (project / ".git/index").read_bytes() == index
    assert git(project, "rev-parse", "HEAD") == head
    assert git(project, "status", "--porcelain") == "?? draft.txt"


def test_checkpoint_skips_a_lane_in_the_middle_of_a_merge(cli, project):
    lane = lane_run(cli, project)
    git(lane, "branch", "other")
    (lane / "value.txt").write_text("lane\n", encoding="utf-8")
    git(lane, "add", "value.txt")
    git(lane, "commit", "-qm", "lane side")
    git(lane, "switch", "-q", "other")
    (lane / "value.txt").write_text("other\n", encoding="utf-8")
    git(lane, "add", "value.txt")
    git(lane, "commit", "-qm", "other side")
    git(lane, "switch", "-q", "factory/t1")
    head = git(lane, "rev-parse", "HEAD")
    subprocess.run(["git", "merge", "other"], cwd=lane, capture_output=True)
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and data["committed"] is False and data["skipped_in_progress"] == "MERGE_HEAD", data
    assert git(lane, "rev-parse", "HEAD") == head
    skipped = [e for e in record(project, "t1")["history"] if e["event"] == "checkpoint_skipped_in_progress"]
    assert skipped and skipped[-1]["detail"]["state"] == "MERGE_HEAD", skipped


def test_checkpoint_catches_a_secret_under_a_non_ascii_path(cli, project):
    lane = lane_run(cli, project)
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    (lane / "café").mkdir()
    (lane / "café" / ".env").write_text("TOKEN=not-a-real-token\n", encoding="utf-8")
    (lane / "clé.pem").write_text("not a key\n", encoding="utf-8")
    code, data, _ = cli(lane, "checkpoint", "t1", "--session", "t1")
    assert code == 0 and sorted(data["skipped_secret"]) == ["café/.env", "clé.pem"], data
    tree = subprocess.run(["git", "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "HEAD"], cwd=lane,
                          capture_output=True, text=True).stdout.splitlines()
    assert "café/.env" not in tree and "clé.pem" not in tree and "value.txt" in tree, tree


def test_resume_scans_worktrees_once_and_refreshes_after_branch_change(cli, project, tmp_path):
    from unittest.mock import call, patch

    from conftest import PLUGIN
    from factory_cli import common, resume

    base = git(project, "rev-parse", "HEAD")
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "fares", str(lane), base)
    git(project, "branch", "stops", base)
    for name in ("fares", "stops"):
        assert cli(project, "run", "create", name, "--branch", name, "--base-sha", base)[0] == 0

    ctx = common.Context(project, PLUGIN)
    for expected in ("fares", "stops"):
        git(lane, "switch", "-q", expected)
        with patch.object(common, "_git_out", wraps=common._git_out) as git_out:
            found = resume.mine(ctx, "fresh", str(lane))
        assert [(record["ticket"], path) for record, path in found] == [(expected, lane.resolve())]
        assert git_out.call_args_list.count(call(project, "worktree", "list", "--porcelain")) == 1


def test_checkpoint_skips_a_checkout_that_switched_after_discovery(project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import common, resume

    ctx = common.Context(project, PLUGIN)
    branch = git(project, "branch", "--show-current")
    head = git(project, "rev-parse", "HEAD")
    run = {"ticket": "orders", "phase": "build", "branch": branch}
    (project / "draft.txt").write_text("Keep this draft.")
    git(project, "switch", "-qc", "different")
    outcome = resume.checkpoint(ctx, run, project, None)
    assert not outcome["committed"] and "branch" in outcome["error"]
    assert git(project, "status", "--porcelain") == "?? draft.txt"
    git(project, "switch", "-q", branch)
    real = resume.untracked.stage

    def change_after_staging(lane):
        real(lane)
        git(lane, "switch", "-q", "different")

    monkeypatch.setattr(resume.untracked, "stage", change_after_staging)
    outcome = resume.checkpoint(ctx, run, project, None)
    assert not outcome["committed"] and "branch" in outcome["error"]
    assert git(project, "rev-parse", "HEAD") == head
    assert git(project, "diff", "--cached", "--name-only") == "draft.txt"


def test_resume_observes_the_latest_rerun_without_repeating_a_failure(cli, project, tmp_path):
    from test_next_step import note
    from test_stop_continue import HOST, OWNER, SESSION, TICKET, own, setup_committed

    setup_committed(cli, project)
    own(cli, project, "--lane", "fast")
    path = tmp_path / "checks.json"
    path.write_text(json.dumps([{"check": "private-command", "result": "fail"}]))
    session = ("--session", SESSION)
    verify = ("run", "advance", TICKET, "verify", *session)
    verdict = ("run", "verdict", TICKET, *session, "--evidence-file", str(path), "--verdict")
    assert cli(project, *verify, env=OWNER)[0] == 0
    assert cli(project, *verdict, "fail", env=OWNER)[0] == 0
    first = note(cli, project, HOST)
    assert cli(project, *verify, env=OWNER)[0] == 0
    assert cli(project, *verdict, "flaky", env=OWNER)[0] == 0
    later = note(cli, project, HOST)
    assert "last verdict flaky" in later and "last verdict fail" not in later
    assert "last verdict fail" in first and f"sstack run show {TICKET}" in first
    assert "--check" not in first and "private-command" not in first + later
    assert "sstack run show" not in later and f"factory verify {TICKET}" in later
    row, = cli(project, "status", "--work", *session, env=OWNER)[1]["runs"]
    assert row["last_verdict"]["result"] == "flaky" and row["phase"] == "verify"


def test_invalid_newer_outcome_never_restores_an_older_failure():
    from factory_cli import runs, work_status

    first = {"event": "verdict", "detail": {"verdict": "fail"}}
    for detail in (None, {}, {"verdict": "private note"}, {"verdict": []}):
        history = [first, {"event": "rerun", "detail": detail}]
        assert runs.latest_verification({"history": history}) == {}
        assert work_status._last_verdict({"history": history}) is None
