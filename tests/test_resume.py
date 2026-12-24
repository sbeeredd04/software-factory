"""Crash durability (DE7, DE8): a killed process leaves a readable record, a lane's edits are
checkpointed as a wip commit, and a new session is told where each of its runs stands.

FACTORY_FAULT plants a fault in the kernel's atomic write: `kill` SIGKILLs the process after
the temp file is written and before the rename, `enospc` raises a disk-full error there.
"""

from __future__ import annotations

import json
import signal
import subprocess
from pathlib import Path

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
