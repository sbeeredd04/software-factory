"""Shared kernel helpers (ARCHITECTURE.md AD-4): atomic writes leave no partial state."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import CLI, git
from factory_cli import common


def test_atomic_write_failure_keeps_target_and_leaves_no_temp(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "record.json"
    target.write_text("original\n", encoding="utf-8")

    def broken_replace(src: str, dst: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", broken_replace)
    with pytest.raises(OSError):
        common.atomic_write(target, "new\n")
    assert target.read_text(encoding="utf-8") == "original\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["record.json"]


def test_a_file_name_that_is_no_utf8_is_written_and_read_back_as_it_is() -> None:
    name = b"caf\xe9.py".decode("utf-8", "surrogateescape")
    assert json.loads(common.dumps({"path": name}).encode("utf-8")) == {"path": name}


def test_atomic_write_replaces_content(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b.txt"
    common.atomic_write(target, "x\n")
    assert target.read_text(encoding="utf-8") == "x\n"
    assert sorted(p.name for p in target.parent.iterdir()) == ["b.txt"]


def started_in(folder: Path) -> str:
    """The line a session gets that Claude Code started in folder: no --project, the folder in CLAUDE_PROJECT_DIR."""
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(folder)}
    env.pop("FACTORY_UNATTENDED", None)
    out = subprocess.run([sys.executable, str(CLI), "status"], capture_output=True, text=True, env=env, cwd=folder, check=True)
    return json.loads(out.stdout)["line"]


@pytest.mark.parametrize("below", ["app", "app/src/deep"])
def test_a_session_started_in_a_subfolder_finds_the_project(cli, project: Path, below: str) -> None:
    """It took the subfolder for a project that is not set up, so the guard protected nothing there."""
    assert cli(project, "setup")[0] == 0
    (project / below).mkdir(parents=True)
    assert "set up;" in started_in(project / below)
    assert common._set_up_above(project / below) == project


def test_a_session_whose_start_folder_is_gone_keeps_its_project(cli, project: Path) -> None:
    """A switch to a branch without that folder removes it, and the guard protected nothing from then on."""
    assert cli(project, "setup")[0] == 0
    assert common._set_up_above(project / "billing" / "src") == project
    lane = project.parent / "a lane"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    assert common._set_up_above(lane / "billing") == lane
    run = project / ".factory" / "runs" / "t1.json"
    run.write_text("{}", encoding="utf-8")
    event = {"tool_name": "Write", "cwd": str(project), "tool_input": {"file_path": str(run)}}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project / "billing")}
    out = subprocess.run([sys.executable, str(CLI), "guard"], input=json.dumps(event), capture_output=True, text=True, env=env,
                         cwd=project, check=True)
    assert "kernel state" in out.stdout


def test_a_project_set_up_in_a_subfolder_is_found_from_below_it_and_wins_there(cli, project: Path) -> None:
    (project / "app" / "src").mkdir(parents=True)
    assert cli(project / "app", "setup")[0] == 0
    assert common._set_up_above(project / "app" / "src") == project / "app"
    assert cli(project, "setup")[0] == 0
    assert common._set_up_above(project / "app") == project / "app"


def test_a_folder_a_hook_only_left_its_notes_in_is_no_project(cli, project: Path) -> None:
    """Before the project was found from there, a hook could leave a .factory/ of its own in the subfolder."""
    assert cli(project, "setup")[0] == 0
    (project / "app" / ".factory" / "autopilot").mkdir(parents=True)
    assert common._set_up_above(project / "app") == project


def test_a_folder_outside_any_repository_is_its_own_project(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert common.resolve_project(None) == tmp_path.resolve()


def test_local_branch_file_requires_a_bounded_regular_file(project, monkeypatch):
    (project / "alias").symlink_to("README.md")
    git(project, "add", "alias")
    git(project, "commit", "-qm", "Link")
    tip = git(project, "rev-parse", "HEAD")
    run = subprocess.run

    def offline(args, **kwargs):
        assert kwargs["env"]["GIT_NO_LAZY_FETCH"] == "1"
        assert kwargs["env"]["GIT_ALLOW_PROTOCOL"] == ""
        assert "--no-replace-objects" in args
        return run(args, **kwargs)

    monkeypatch.setattr(subprocess, "run", offline)
    assert common.local_branch_file(project, "main", "README.md", 5) == (tip, "test\n")
    for branch, path, cap in [("main", "README.md", 4), ("main", "alias", 20), ("absent", "README.md", 20)]:
        assert common.local_branch_file(project, branch, path, cap) is None
