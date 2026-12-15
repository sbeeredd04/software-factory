"""Unattended mode is per Claude Code session: the launcher marks its own session (AUTOPILOT-DESIGN 4).

A person's session in the same project keeps normal behaviour: no question rule, no merge guard.
"""

from __future__ import annotations

import json
from pathlib import Path

from test_authority import grant
from test_land import integration
from test_stop_continue import QUESTION

AUTOPILOT = "ap-1"
HUMAN = "person-1"


def mark(cli, project: Path, host: str = AUTOPILOT) -> None:
    code, data, _ = cli(project, "autopilot", "mark", env={"CLAUDE_CODE_SESSION_ID": host})
    assert code == 0, data


def unattended(cli, project: Path, host: str | None) -> bool:
    env = {"CLAUDE_CODE_SESSION_ID": host} if host else None
    return cli(project, "status", env=env)[1]["unattended"]


def guard(cli, project: Path, command: str, host: str) -> str | None:
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "cwd": str(project), "session_id": host,
               "tool_input": {"command": command}}
    code, data, _ = cli(project, "guard", stdin=json.dumps(payload))
    assert code == 0
    return data["hookSpecificOutput"]["permissionDecisionReason"] if data else None


def stop(cli, project: Path, host: str) -> dict | None:
    code, data, _ = cli(project, "stop", stdin=json.dumps({"session_id": host, **QUESTION}))
    assert code == 0, data
    return data


def test_only_the_marked_session_is_unattended(cli, project):
    cli(project, "setup")
    mark(cli, project)
    assert (unattended(cli, project, AUTOPILOT), unattended(cli, project, HUMAN), unattended(cli, project, None)) == (
        True, False, False)


def test_an_attended_session_beside_the_autopilot_keeps_normal_behaviour(cli, project):
    integration(cli, project)
    mark(cli, project)
    assert guard(cli, project, "git merge factory/t1", HUMAN) is None
    assert stop(cli, project, HUMAN) is None
    assert "only factory land" in guard(cli, project, "git merge factory/t1", AUTOPILOT)
    assert stop(cli, project, AUTOPILOT)["decision"] == "block"


def test_session_start_marks_a_launched_session_again_after_clear(cli, project):
    cli(project, "setup")
    event = json.dumps({"hook_event_name": "SessionStart", "session_id": "ap-2", "source": "clear"})
    code, _, _ = cli(project, "status", "--hook", stdin=event, env={"FACTORY_UNATTENDED": "1"})
    assert code == 0 and unattended(cli, project, "ap-2") is True
    code, _, _ = cli(project, "status", "--hook", stdin=json.dumps({"session_id": HUMAN, "source": "startup"}))
    assert code == 0 and unattended(cli, project, HUMAN) is False


def test_the_grants_file_no_longer_switches_unattended_on(cli, project):
    cli(project, "setup")
    grant(project, "unattended = true\n")
    assert unattended(cli, project, HUMAN) is False


def test_a_corrupt_mark_store_counts_as_unattended(cli, project):
    cli(project, "setup")
    store = project / ".factory" / "autopilot" / "sessions.json"
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text("{", encoding="utf-8")
    assert unattended(cli, project, HUMAN) is True


def test_the_agent_cannot_forge_or_drop_its_mark(cli, project):
    integration(cli, project)
    mark(cli, project)
    assert "kernel state" in guard(cli, project, "echo {} > .factory/autopilot/sessions.json", HUMAN)
    for command in ("CLAUDE_CODE_SESSION_ID=x factory land t1 --session s", "unset CLAUDE_CODE_SESSION_ID"):
        assert "director's setting" in guard(cli, project, command, AUTOPILOT)


def test_the_director_unmarks_a_session_from_their_own_shell(cli, project):
    cli(project, "setup")
    mark(cli, project)
    code, data, _ = cli(project, "autopilot", "unmark", AUTOPILOT, tty=True)
    assert code == 0 and data == {"session": AUTOPILOT, "removed": True}, data
    assert unattended(cli, project, AUTOPILOT) is False


def test_no_unmark_from_below_a_claude_process_even_on_a_terminal(cli, project):
    cli(project, "setup")
    mark(cli, project)
    code, data, _ = cli(project, "autopilot", "unmark", AUTOPILOT, tty="claude")
    assert code == 1 and data["error"]["code"] == "unmark_refused", data
    assert unattended(cli, project, AUTOPILOT) is True


def test_no_unmark_without_a_terminal(cli, project):
    cli(project, "setup")
    mark(cli, project)
    code, data, _ = cli(project, "autopilot", "unmark", AUTOPILOT, stdin="")
    assert code == 1 and data["error"]["code"] == "unmark_refused", data
    assert unattended(cli, project, AUTOPILOT) is True


def test_an_unattended_process_cannot_unmark(cli, project):
    cli(project, "setup")
    mark(cli, project)
    for env in ({"CLAUDE_CODE_SESSION_ID": AUTOPILOT}, {"FACTORY_UNATTENDED": "1"}):
        code, data, _ = cli(project, "autopilot", "unmark", AUTOPILOT, env=env)
        assert code == 1 and data["error"]["code"] == "unmark_refused", data
    assert unattended(cli, project, AUTOPILOT) is True


def test_the_guard_denies_unmark_in_a_marked_session(cli, project):
    integration(cli, project)
    mark(cli, project)
    for command in ("factory autopilot unmark ap-1", "plugins/factory/bin/factory autopilot unmark person-1"):
        assert "mark" in (guard(cli, project, command, AUTOPILOT) or ""), command
    assert guard(cli, project, "factory autopilot unmark ap-1", HUMAN) is None
