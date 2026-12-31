"""The command that comes next for a run (next_step.py): the resume note, strike, next and the Stop hook name the same one,
and the kernel takes it, as it is written, from the session it is told to.
"""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path

import pytest

from conftest import git
from test_assumed import ONE
from test_authority import UNATTENDED
from test_branch_state import HOST, fast_lane
from test_land import finish, integration, record, start
from test_strike import decided, strike

VERIFY = ("verify", "t1", "--session", "h1", "--timeout", "30")


def note(cli, where: Path, host: str = "h1") -> str:
    event = {"session_id": host, "cwd": str(where), "hook_event_name": "SessionStart", "source": "resume"}
    said = cli(where, "status", "--hook", stdin=json.dumps(event), env={"CLAUDE_CODE_SESSION_ID": host})[1]
    return said["hookSpecificOutput"]["additionalContext"]


def stop(cli, where: Path, host: str = "h1", message: str = "", env: dict | None = None) -> str:
    event = {"session_id": host, "cwd": str(where), "last_assistant_message": message}
    return (cli(where, "stop", stdin=json.dumps(event), env={"CLAUDE_CODE_SESSION_ID": host, **(env or {})})[1] or {}).get("reason", "")


def after(said: str) -> str:
    return re.split(r"(?:next|still open): ", said, maxsplit=1)[1].split(". This session's id")[0]


def commands(step: str) -> list[list[str]]:
    """The run, begin, verify, seal and land commands a step names, in their order, without a full stop that ends it."""
    return [shlex.split(found)[1:] for found in re.findall(r"factory (?:run|begin|verify|seal|land) [^,]*?(?=,|\.?$|\.? Or )", step)]


def verified(cli, project: Path) -> None:
    decided(cli, project, ONE, seal=False)
    assert cli(project, *VERIFY, env=HOST)[1]["phase"] == "integrate"


def test_while_a_struck_line_waits_every_place_names_verify_and_none_names_seal(cli, project: Path):
    verified(cli, project)
    said = [strike(project, 1)[1]["next_step"], note(cli, project), stop(cli, project),
            cli(project, "next", "--session", "h1", env=HOST)[1]["reason"]]
    steps = [after(text) for text in said]
    assert all(commands(step) == [["verify", "t1", "--session", "h1"]] for step in steps), steps
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    assert commands(after(note(cli, project))) == [["seal", "t1", "--session", "h1"]]
    assert cli(project, "seal", "t1", "--session", "h1", env=HOST)[1]["phase"] == "done"


def test_a_line_struck_at_merge_ready_is_claimed_first_and_next_offers_the_rework(cli, project: Path):
    """land released the claim, and next said that the run waits for the director's merge, which the kernel refuses now."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assert cli(lane, "assume", "t1", "--session", "t1", "--text", ONE)[0] == 0
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    alone = {**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "loop"}
    assert cli(lane, "land", "t1", "--session", "t1", env={**alone, "CLAUDE_CODE_SESSION_ID": "t1"})[1]["merge_ready"]
    assert cli(lane, "next", "--session", "loop", env=alone)[1]["ticket"] is None
    step = strike(lane, 1)[1]["next_step"]
    assert commands(step) == [["run", "claim", "t1", "--session", "h1"], ["verify", "t1", "--session", "h1"]], step
    assert cli(lane, "next", "--session", "loop", env=alone)[1]["ticket"] == "t1"
    for words in commands(step):
        code, data, _ = cli(lane, *words)
        assert code == 0, data
    assert data["verdict"] == "pass"


def test_a_line_struck_while_another_session_works_names_no_command_that_is_refused(cli, project: Path):
    verified(cli, project)
    step = strike(project, 1, env={"CLAUDE_CODE_SESSION_ID": "director"})[1]["next_step"]
    assert "another session holds it until" in step and "factory verify" not in step, step


@pytest.mark.parametrize("env", [{}, UNATTENDED], ids=["attended", "unattended"])
def test_the_stop_hook_offers_factory_ask_only_where_the_kernel_takes_it(cli, project: Path, env: dict):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    ask = ("ask", "--ticket", "t1", "--session", "h1", "--action", "a", "--cost", "none", "--risk", "none", "--default", "d", "--yes-no", "y?")
    assert "factory ask --ticket t1 --session h1" in stop(cli, project, env=env)
    assert cli(project, "run", "advance", "t1", "verify", "--session", "h1", env=HOST)[0] == 0
    for message in ("", "Shall I go on?"):
        assert "factory ask" not in stop(cli, project, message=message, env=env)
    assert commands(after(stop(cli, project))) == [["verify", "t1", "--session", "h1"]]
    assert cli(project, *ask, env=HOST)[1]["error"]["code"] == "verdict_required"


def test_every_place_names_the_name_the_claim_was_made_under(cli, project: Path):
    """The start line said to pass the session's id to every command, and the kernel refused it for the run it had just named."""
    integration(cli, project)
    assert cli(project, "begin", "t1", "--session", "my label", "--ask", "Do t1.", env=HOST)[0] == 0
    said = note(cli, project)
    assert "pass --session h1 to every factory command, but --session 'my label' for run t1." in said
    assert "factory verify t1 --session 'my label'" in said and "factory verify t1 --session 'my label'" in stop(cli, project)
    assert "factory assume t1 --session 'my label'" in stop(cli, project, message="Shall I?", env=UNATTENDED)
    refused = cli(project, "assume", "t1", "--session", "h1", "--text", "x", env=HOST)[1]["error"]
    assert refused["code"] == "claimed_by_other" and "--session 'my label'" in refused["message"]
    assert cli(project, "assume", "t1", "--session", "my label", "--text", "x", env=HOST)[0] == 0


def test_after_an_edit_the_note_names_verify_and_before_the_commit_no_bare_seal(cli, project: Path):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    (project / "value.txt").write_text("new\n", encoding="utf-8")
    (project / "test_value.py").write_text("assert open('value.txt').read() == 'new\\n'\n", encoding="utf-8")
    assert cli(project, *VERIFY, env=HOST)[1]["verdict"] == "pass"
    step = after(note(cli, project))
    assert step.startswith("commit only authorized ticket edits")
    assert commands(step) == [["seal", "t1", "--session", "h1"]]
    (project / "value.txt").write_text("newer\n", encoding="utf-8")
    step = after(note(cli, project))
    assert step.startswith("commit only authorized ticket edits")
    assert commands(step) == [["verify", "t1", "--session", "h1"]]


def test_a_run_whose_branch_is_not_checked_out_is_begun_again_first(cli, project: Path):
    """verify is refused on another branch; begin finds the run's own, here or in the lane that has it."""
    integration(cli, project)
    fast_lane(cli, project, "t1")
    git(project, "switch", "-q", "dev")
    step = after(note(cli, project))
    assert commands(step)[0] == ["begin", "t1", "--session", "h1"], step
    assert cli(project, *commands(step)[0], env=HOST)[1]["branch"] == "factory/t1"
    git(project, "switch", "-q", "dev")
    lane = project.parent / "a lane"
    git(project, "worktree", "add", "-q", str(lane), "factory/t1")
    assert f"next: cd {shlex.quote(str(lane.resolve()))} && factory begin t1 --session h1" in note(cli, project)


def test_a_checkpoints_note_names_no_folder_of_this_machine(cli, project: Path):
    """It goes into a commit message."""
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    (lane / "value.txt").write_text("half\n", encoding="utf-8")
    event = {"session_id": "t1", "cwd": str(lane), "hook_event_name": "PreCompact"}
    code, data, _ = cli(project, "checkpoint", "--hook", stdin=json.dumps(event), env={**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "t1"})
    assert code == 0 and data["checkpoints"][0]["committed"], data
    said = git(lane, "log", "-1", "--format=%B")
    assert "Factory-Resume: Resume run t1" in said and str(project.parent) not in said, said
    assert record(project, "t1")["phase"] in said
