"""Commands the kernel prints carry this session's real id, and a relaunched session finds its runs.

next and the resume notes name the session instead of a <session> placeholder; an unattended note for
a run in integrate says --remote. The waker mints the session id of the claude it launches and, once that
launch dies, ends its claims, so the relaunch takes the runs over and its SessionStart note names them.
The guard lets a command read $CLAUDE_CODE_SESSION_ID and still refuses setting it. No agent CLI runs here.
"""

from __future__ import annotations

import json
import subprocess

from test_authority import UNATTENDED
from test_land import finish, integration, start
from test_next import _imported
from test_resume import precompact
from test_unattended_session import AUTOPILOT, guard, mark
from test_waker import LATE, wake

DEAD = "11111111-2222-4333-8444-555555555555"


def session_start(cli, where, host: str, env: dict) -> str:
    event = {"session_id": host, "cwd": str(where), "hook_event_name": "SessionStart", "source": "startup"}
    code, data, _ = cli(where, "status", "--hook", stdin=json.dumps(event), env=env)
    assert code == 0, data
    return data["hookSpecificOutput"]["additionalContext"]


def test_next_names_the_given_session_or_this_claude_code_session(cli, project):
    _imported(project, "b-imported")
    reason = cli(project, "next", "--session", "s-9")[1]["reason"]
    assert "--session s-9" in reason and "<session>" not in reason, reason
    reason = cli(project, "next", env={"CLAUDE_CODE_SESSION_ID": "cc-7"})[1]["reason"]
    assert "--session cc-7" in reason, reason


def test_a_precompact_note_names_the_session(cli, project):
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    code, data = precompact(cli, lane)
    assert code == 0 and "--session s" in data["resume"] and "<session>" not in data["resume"], data


def test_an_unattended_note_for_a_run_in_integrate_names_the_land_that_works(cli, project):
    """With no remote land records merge-ready; the name to pass is the one the claim was made under."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    env = {**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "cc-1"}
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=env)[0] == 0
    text = session_start(cli, lane, "cc-1", env)
    assert "next: factory land t1 --session t1." in text, text


def test_a_relaunched_unattended_session_resumes_the_dead_launchs_expired_claim(cli, project):
    integration(cli, project)
    start(cli, project, "t1", "test -f built.txt")
    assert cli(project, "run", "claim", "t1", "--session", "t1",
               env={**UNATTENDED, "CLAUDE_CODE_SESSION_ID": DEAD})[0] == 0
    later = {**UNATTENDED, "FACTORY_NOW": "2099-01-01T00:00:00Z"}
    assert "Resume run t1" in session_start(cli, project, "fresh", later)
    attended = session_start(cli, project, "person", {"FACTORY_NOW": "2099-01-01T00:00:00Z"})
    assert "Resume run t1" not in attended, attended  # an attended session adopts nothing


def test_the_waker_ends_the_dead_launchs_claims(cli, project, tmp_path):
    integration(cli, project)
    start(cli, project, "t1", "test -f built.txt")
    assert cli(project, "run", "claim", "t1", "--session", "t1",
               env={**LATE, "CLAUDE_CODE_SESSION_ID": DEAD})[0] == 0
    gone = subprocess.Popen(["true"])
    gone.wait()
    state = project / ".factory" / "autopilot" / "waker.json"
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"schema": 1, "woken": [], "last_pid": gone.pid, "last_session": DEAD}))
    data = wake(cli, project, "true", {"FACTORY_NOW": "2026-01-01T01:05:00Z"})
    assert data["action"] == "launched" and data["claims_ended"] == ["t1"], data
    lock = json.loads((project / ".factory" / "runs" / "t1.lock").read_text(encoding="utf-8"))
    assert lock["lease_until"] == "1970-01-01T00:00:00Z", lock
    assert "last_session" not in json.loads(state.read_text())


def test_the_default_command_carries_a_minted_session_id_and_stops_at_merge_ready():
    from factory_cli import waker

    command = waker.default_command(1.5, 10, DEAD)
    assert f"--session-id {DEAD}" in command and "done or merge-ready" in command, command


def test_the_guard_lets_a_command_read_the_session_id_but_not_set_it(cli, project):
    integration(cli, project)
    mark(cli, project)
    for command in ('factory next --session "$CLAUDE_CODE_SESSION_ID"', "echo ${CLAUDE_CODE_SESSION_ID}",
                    "factory next --session=$CLAUDE_CODE_SESSION_ID"):
        assert guard(cli, project, command, AUTOPILOT) is None, command
    for command in ("CLAUDE_CODE_SESSION_ID=x factory next", "export CLAUDE_CODE_SESSION_ID=$CLAUDE_CODE_SESSION_ID",
                    "echo ${CLAUDE_CODE_SESSION_ID:=x}", "unset CLAUDE_CODE_SESSION_ID", "read CLAUDE_CODE_SESSION_ID",
                    "env CLAUDE_CODE_SESSION_ID=x factory next", "echo ${!CLAUDE_CODE_SESSION_ID}"):
        assert "director's setting" in (guard(cli, project, command, AUTOPILOT) or ""), command
