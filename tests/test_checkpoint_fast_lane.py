"""The fast lane works in the main checkout: the Stop hook checkpoints it when unattended (i2).

A killed session fires no hook, so the Stop hook's checkpoint bounds the loss to one turn.
"""

from __future__ import annotations

import json
from pathlib import Path

from conftest import git
from test_authority import UNATTENDED
from test_land import integration

HOST = {"CLAUDE_CODE_SESSION_ID": "h1"}


def fast_lane(cli, project: Path) -> None:
    integration(cli, project)
    code, data, _ = cli(project, "begin", "t1", "--session", "h1", "--ask", "Do t1.", env=HOST)
    assert code == 0, data
    assert git(project, "branch", "--show-current") == "factory/t1"
    (project / "a.txt").write_text("half\n", encoding="utf-8")


def stop(cli, project: Path, host: str, env: dict) -> None:
    event = {"session_id": host, "cwd": str(project), "hook_event_name": "Stop", "stop_hook_active": False}
    code, data, _ = cli(project, "stop", stdin=json.dumps(event), env={"CLAUDE_CODE_SESSION_ID": host, **env})
    assert code == 0, data


def subject(project: Path) -> str:
    return git(project, "log", "-1", "--format=%s")


def test_the_stop_hook_checkpoints_the_fast_lane_when_unattended(cli, project):
    fast_lane(cli, project)
    stop(cli, project, "h1", UNATTENDED)
    assert subject(project).startswith("wip(t1): checkpoint"), subject(project)
    assert " a.txt" not in git(project, "status", "--porcelain")


def test_the_stop_hook_leaves_an_attended_fast_lane_alone(cli, project):
    fast_lane(cli, project)
    stop(cli, project, "h1", {})
    assert not subject(project).startswith("wip("), subject(project)


def test_the_stop_hook_of_another_host_session_does_not_checkpoint_the_fast_lane(cli, project):
    fast_lane(cli, project)
    stop(cli, project, "h2", UNATTENDED)
    assert not subject(project).startswith("wip("), subject(project)
