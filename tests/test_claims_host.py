"""A claim belongs to the Claude Code session that made it, not to its --session label (claims.foreign).

Phase A live test: two concurrent sessions both passed --session s1 and both worked one run, because
the same label from another host session counted as a renewal. These pin the rule: another host
session's claim is claimed_by_other while live and taken_over once expired, writes and releases are
refused, the claim's own lane keeps it across /clear, and SessionStart names the id to pass.
"""

from __future__ import annotations

import json
from pathlib import Path

from factory_cli import continuation
from factory_cli.common import Context
from test_land import integration, start

T = "T-1"
A = {"CLAUDE_CODE_SESSION_ID": "host-a"}
B = {"CLAUDE_CODE_SESSION_ID": "host-b"}
LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def claim(cli, project: Path, label: str, env: dict) -> tuple[int, dict]:
    code, data, _ = cli(project, "run", "claim", T, "--session", label, env=env)
    return code, data


def created(cli, project: Path) -> None:
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "abc123")
    assert code == 0, data
    assert claim(cli, project, "s1", A)[0] == 0


def lock(project: Path) -> dict:
    return json.loads((project / ".factory" / "runs" / f"{T}.lock").read_text(encoding="utf-8"))


def test_the_same_label_from_another_host_session_is_claimed_by_other_while_live(cli, project):
    created(cli, project)
    code, data = claim(cli, project, "s1", B)
    assert code == 1 and data["error"]["code"] == "claimed_by_other", data
    assert lock(project)["host_session"] == "host-a"


def test_the_same_label_from_another_host_session_takes_over_once_expired(cli, project):
    created(cli, project)
    code, data = claim(cli, project, "s1", {**B, **LATER})
    assert code == 0 and data["taken_over"] is True, data
    assert lock(project)["host_session"] == "host-b"


def test_the_same_host_session_still_renews(cli, project):
    created(cli, project)
    code, data = claim(cli, project, "s1", A)
    assert code == 0 and data["taken_over"] is False, data


def test_another_host_session_cannot_write_or_release_under_the_same_label(cli, project):
    created(cli, project)
    code, data, _ = cli(project, "run", "advance", T, "plan", "--session", "s1", env=B)
    assert code == 1 and data["error"]["code"] == "claimed_by_other", data
    code, data, _ = cli(project, "run", "release", T, "--session", "s1", env=B)
    assert code == 1 and data["error"]["code"] == "claimed_by_other", data
    assert cli(project, "run", "advance", T, "plan", "--session", "s1", env=A)[0] == 0


def test_the_claims_own_lane_keeps_it_after_the_host_session_changes(cli, project):
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=A)[0] == 0
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=B)  # /clear in the lane
    assert code == 0 and data["taken_over"] is False, data
    code, data, _ = cli(project, "run", "claim", "t1", "--session", "t1", env={"CLAUDE_CODE_SESSION_ID": "host-c"})
    assert code == 1 and data["error"]["code"] == "claimed_by_other", data


def test_session_start_names_the_id_to_pass_as_session(cli, project):
    integration(cli, project)
    event = {"session_id": "abc-123", "hook_event_name": "SessionStart", "source": "startup"}
    code, data, _ = cli(project, "status", "--hook", stdin=json.dumps(event))
    assert code == 0, data
    assert "pass --session abc-123 to every factory command" in data["hookSpecificOutput"]["additionalContext"]


def test_the_stop_reason_fills_in_the_session_id(project, monkeypatch, tmp_path):
    (project / ".factory" / "cache").mkdir(parents=True)
    monkeypatch.setattr(continuation, "reason", lambda ctx, event: "run factory next --session <session> and work it.")
    monkeypatch.setattr(continuation, "fingerprint", lambda ctx, host, cwd: "x")
    ctx = Context(project=project, plugin_root=tmp_path)
    why = continuation.decide(ctx, {"session_id": "abc-123"})
    assert why == "run factory next --session abc-123 and work it."


def test_an_unattended_process_without_a_session_id_is_refused(cli, project):
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "abc123")
    assert code == 0, data
    code, data = claim(cli, project, "s1", {"FACTORY_UNATTENDED": "1"})
    assert code == 1 and data["error"]["code"] == "no_session", data
    assert not (project / ".factory" / "runs" / f"{T}.lock").exists()


def test_an_unattended_process_without_a_session_id_cannot_write_a_claimed_run(cli, project):
    created(cli, project)
    code, data, _ = cli(project, "run", "release", T, "--session", "s1", env={"FACTORY_UNATTENDED": "1"})
    assert code == 1 and data["error"]["code"] == "no_session", data
