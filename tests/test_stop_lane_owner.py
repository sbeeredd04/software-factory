"""A session that owns a run only by working in its lane is held at most once per turn (round 3).

The claim's own session, or a marked (unattended) session, keeps the full continuation rule. Any
other session in the lane, a person's or the agent's after /clear in an attended run, is told
once that an autopilot run owns the lane, and its next stop in the turn is allowed.
"""

from __future__ import annotations

from conftest import git
from test_lean import ASK, SESSION, TICKET, setup_committed
from test_stop_continue import OWNER, stop


def lane_run(cli, project):
    setup_committed(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane))
    assert cli(lane, "begin", TICKET, "--session", SESSION, "--ask", ASK, env=OWNER)[0] == 0
    return lane


def test_an_unmarked_session_in_the_lane_is_held_once_per_turn(cli, project):
    lane = lane_run(cli, project)
    data = stop(cli, project, {"cwd": str(lane)}, host="cc-person")
    assert data["decision"] == "block" and "an autopilot run owns this lane" in data["reason"].lower(), data
    assert "continue it" not in data["reason"]
    (lane / "edit.txt").write_text("person's work\n", encoding="utf-8")
    assert stop(cli, project, {"cwd": str(lane), "stop_hook_active": True}, host="cc-person") is None


def test_a_marked_session_in_the_lane_keeps_the_full_rule(cli, project):
    lane = lane_run(cli, project)
    assert cli(project, "autopilot", "mark", env={"CLAUDE_CODE_SESSION_ID": "ap-2"})[0] == 0
    assert stop(cli, project, {"cwd": str(lane)}, host="ap-2")["decision"] == "block"
    (lane / "edit.txt").write_text("agent's work\n", encoding="utf-8")
    assert stop(cli, project, {"cwd": str(lane), "stop_hook_active": True}, host="ap-2")["decision"] == "block"


def test_the_claims_own_session_keeps_the_full_rule(cli, project):
    lane = lane_run(cli, project)
    assert stop(cli, project, {"cwd": str(lane)})["decision"] == "block"
    (lane / "edit.txt").write_text("agent's work\n", encoding="utf-8")
    assert stop(cli, project, {"cwd": str(lane), "stop_hook_active": True})["decision"] == "block"
