"""land refuses a lane whose commits change the kernel's or the director's files under .factory/ (round 3)."""

from __future__ import annotations

import pytest

from conftest import git
from test_land import TIMEOUT, finish, integration, start


@pytest.mark.parametrize("path", [".factory/authority.toml", ".factory/autopilot/sessions.json",
                                  ".factory/cache/land.json", ".factory/queue/state.json"])
def test_land_refuses_a_lane_that_changes_kernel_state(cli, project, path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / path).parent.mkdir(parents=True, exist_ok=True)
    finish(cli, lane, "t1", {"value.txt": "new\n", path: "{}\n"}, commit=False)
    git(lane, "add", "-f", "-A")
    git(lane, "commit", "-q", "-m", "feat: t1")
    tip = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert code == 1 and data["error"]["code"] == "kernel_state_in_lane", data
    assert path in data["error"]["message"] and git(project, "rev-parse", "HEAD") == tip


def test_land_refuses_a_lane_that_carries_another_runs_record(cli, project):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / ".factory" / "runs").mkdir(parents=True, exist_ok=True)
    finish(cli, lane, "t1", {"value.txt": "new\n", ".factory/runs/t9.json": "{}\n"}, commit=False)
    git(lane, "add", "-f", "-A")
    git(lane, "commit", "-q", "-m", "feat: t1")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert code == 1 and data["error"]["code"] == "kernel_state_in_lane", data
    assert ".factory/runs/t9.json" in data["error"]["message"]
