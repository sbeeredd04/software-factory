"""How a verified run ends: every command that names the next step names the same one, and that one works.

With a remote the step is land --remote, which opens the pull request. Without one seal ends the run. The kernel merges only a
lane into an integration branch, and a spike ends with its decision wherever it was verified.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import git
from test_first_run import repository, set_up
from test_land import finish, integration, record, start
from test_land_remote import GREEN, fake_gh
from test_trunk import A, ALONE, roomy, say_hello, server

ASK = ("--ask", "fix the greeting so that it says hello")


def lane_of(cli, project: Path, base: str, env: dict = A) -> Path:
    """t1 verified in a lane cut from base."""
    lane = project.parent / "the lane"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), base)
    code, data, _ = cli(lane, "begin", "t1", "--session", env["CLAUDE_CODE_SESSION_ID"], *ASK, env=env)
    assert code == 0, data
    say_hello(cli, lane, "t1", env)
    return lane


def note(cli, where: Path, env: dict) -> str:
    event = {"session_id": env["CLAUDE_CODE_SESSION_ID"], "cwd": str(where), "hook_event_name": "SessionStart", "source": "resume"}
    return cli(where, "status", "--hook", stdin=json.dumps(event), env=env)[1]["hookSpecificOutput"]["additionalContext"]


@pytest.mark.parametrize("env, refusal", [(A, "no_integration_branch"), (ALONE, "remote_required")], ids=["attended", "unattended"])
@pytest.mark.parametrize("where", ["lane", "main checkout"])
def test_with_a_remote_every_command_names_the_pull_request(cli, tmp_path: Path, env: dict, refusal: str, where: str):
    """land named seal, "which ends the run", and seal left it open: the two pointed at each other."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    roomy(project)
    server(project, "main")
    session = env["CLAUDE_CODE_SESSION_ID"]
    assert env is A or cli(project, "preflight", env=env)[1]["ok"]
    if where == "lane":
        project = lane_of(cli, project, "main", env)
    else:
        assert cli(project, "begin", "t1", "--session", session, *ASK, env=env)[0] == 0
        say_hello(cli, project, "t1", env)
    step = f"factory land t1 --session {session} --remote"
    assert f"next: {step}." in note(cli, project, env)
    code, data, _ = cli(project, "land", "t1", "--session", session, env=env)
    assert (code, data["error"]["code"]) == (1, refusal) and step in data["error"]["message"], data
    assert "factory seal" not in data["error"]["message"]
    code, sealed, _ = cli(project, "seal", "t1", "--session", session, env=env)
    assert (code, sealed["phase"]) == (0, "integrate") and step in sealed["next_step"], sealed
    code, data, _ = cli(project, *step.split()[1:], env={**env, **fake_gh(tmp_path, git(project, "rev-parse", "HEAD"), GREEN)})
    assert (code, data["merge_ready"], data["into"]) == (0, True, "main"), data


def test_without_a_remote_land_names_seal_for_a_run_that_has_no_lane(cli, project: Path):
    """It asked for a checkout of dev, and there for a lane that this run never had."""
    integration(cli, project)
    assert cli(project, "begin", "t1", "--session", "t1", "--ask", "Do t1.")[0] == 0
    (project / "test_value.py").write_text("import pathlib\n\n\ndef test_it():\n    assert pathlib.Path('value.txt').exists()\n")
    folder = project / ".factory" / "tickets" / "t1" / "examples"
    folder.mkdir(parents=True)
    (folder / "accept-it.sh").write_text("# run: grep -qx new value.txt\n")
    (folder / "NO_REJECT.md").write_text("Nothing to refuse.\n")
    assert cli(project, "freeze", "t1")[0] == 0
    finish(cli, project, "t1", {"value.txt": "new\n"}, commit=False)
    git(project, "add", "value.txt", "test_value.py", ".factory")  # not -A: Python may have left its byte code beside the test
    git(project, "commit", "-q", "-m", "feat: t1")
    code, data, _ = cli(project, "land", "t1", "--session", "t1")
    assert (code, data["error"]["code"]) == (1, "not_a_lane") and "factory seal t1 --session t1" in data["error"]["message"], data
    assert cli(project, "seal", "t1", "--session", "t1")[1]["phase"] == "done"


def test_land_remote_without_a_remote_names_the_step_that_works(cli, project: Path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--remote")
    assert (code, data["error"]["code"]) == (1, "no_remote") and "run factory land t1 --session t1" in data["error"]["message"], data
    assert cli(lane, "land", "t1", "--session", "t1")[1]["phase"] == "done"


@pytest.mark.parametrize("way", ["push it", "name it"])
def test_a_local_dev_beside_a_remote_main_is_named_with_the_two_ways_out(cli, tmp_path: Path, way: str):
    """The refusal denied a branch that is there. Either way out that it names makes the same land merge into it."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    server(project, "main")
    git(project, "switch", "-q", "-c", "dev")
    lane = lane_of(cli, project, "dev")
    code, data, _ = cli(lane, "land", "t1", "--session", "host-a", env=A)
    said = data["error"]["message"]
    assert (code, data["error"]["code"]) == (1, "no_integration_branch") and "'dev' is only here" in said, data
    assert "git push origin dev" in said and "authority.toml" in said and "has no integration branch" not in said
    assert "'dev' is only here" in cli(lane, "seal", "t1", "--session", "host-a", env=A)[1]["next_step"]
    if way == "push it":
        git(project, "push", "-q", "origin", "dev")
    else:
        (project / ".factory" / "authority.toml").write_text('[run]\nintegration_branch = "dev"\n', encoding="utf-8")
    code, data, _ = cli(lane, "land", "t1", "--session", "host-a", env=A)
    assert (code, data["phase"], data["into"]) == (0, "done", "dev"), data


def spike(cli, project: Path, where: Path, tried: bool = False) -> None:
    """A spike verified in where: its example asks for the decision, and the decision is recorded."""
    folder = project / ".factory" / "tickets" / "t1" / "examples"
    folder.mkdir(parents=True)
    (folder.parent / "ticket.md").write_text("---\nkind: spike\n---\n\nDecide: are prices integers?\n", encoding="utf-8")
    (folder / "accept-decided.sh").write_text("# run: grep -rqs 'prices are integers' \"$(git rev-parse --git-common-dir)/../.factory/intent\"\n")
    (folder / "NO_REJECT.md").write_text("A decision has no wrong input.\n", encoding="utf-8")
    assert cli(where, "begin", "t1", "--session", "s")[0] == 0
    assert cli(where, "freeze", "t1")[0] == 0
    assert cli(where, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    if tried:
        (where / "try.txt").write_text("tried\n", encoding="utf-8")
        git(where, "add", "try.txt")
        git(where, "commit", "-q", "-m", "chore: try it")
    assert cli(where, "intent", "append", "--type", "decision", "--source", "event", "--text", "prices are integers")[0] == 0
    code, data, _ = cli(where, "verify", "t1", "--session", "s")
    assert (code, data["verdict"]) == (0, "pass"), data


@pytest.mark.parametrize("remote", [False, True], ids=["no remote", "a remote"])
@pytest.mark.parametrize("in_lane", [False, True], ids=["main checkout", "lane"])
def test_a_passed_spike_ends_with_its_decision(cli, project: Path, remote: bool, in_lane: bool):
    """It has no commit to land and no pull request to open, and land asked for both."""
    integration(cli, project)
    if remote:
        server(project, "dev")
    where = project
    if in_lane:
        where = project.parent / "lane"
        git(project, "worktree", "add", "-q", "-b", "factory/t1", str(where), "dev")
    spike(cli, project, where)
    for flags in ((), ("--remote",)):
        code, data, _ = cli(where, "land", "t1", "--session", "s", *flags)
        assert (code, data["error"]["code"]) == (1, "nothing_to_land") and "factory seal t1 --session s" in data["error"]["message"], data
    code, sealed, _ = cli(where, "seal", "t1", "--session", "s")
    assert (code, sealed["phase"], sealed["integrated"]) == (0, "done", False), sealed
    assert "ends with its decision" in sealed["report"]["summary"] and "ends with its decision" in sealed["report"]["say"]
    assert record(project, "t1")["claim"] is None


def test_seal_called_outside_the_lane_names_the_lane(cli, project: Path):
    """git switch, which it named, goes to no branch that another worktree has checked out."""
    integration(cli, project)
    lane = project.parent / "the lane"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    spike(cli, project, lane)
    code, data, _ = cli(project, "seal", "t1", "--session", "s")
    assert (code, data["error"]["code"]) == (1, "wrong_branch") and f"cd '{lane}'" in data["error"]["message"], data


def test_what_a_spike_tried_is_said_to_be_on_its_branch(cli, project: Path):
    """No wrong word about code that nobody merges: the report names the branch that holds it."""
    integration(cli, project)
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    spike(cli, project, lane, tried=True)
    sealed = cli(lane, "seal", "t1", "--session", "s")[1]
    assert sealed["phase"] == "done" and "on branch factory/t1, not merged" in sealed["report"]["summary"], sealed
    assert not (project / "try.txt").exists()


def test_unattended_without_a_remote_no_checkout_of_dev_is_asked_for(cli, project: Path):
    """Nothing is merged there, so the run is recorded merge-ready; and once the director merged it, land only records that."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    git(project, "switch", "-q", "main")
    env = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "s"}
    code, sealed, _ = cli(lane, "seal", "t1", "--session", "t1", env=env)
    assert (code, sealed["phase"], sealed["land"]["merge_ready"]) == (0, "integrate", True), sealed
    assert sealed["land"]["tip_before"] == git(project, "rev-parse", "dev") and record(project, "t1")["claim"] is None
    git(project, "switch", "-q", "dev")
    git(project, "merge", "-q", "--no-ff", "-m", "merge t1", "factory/t1")
    git(project, "switch", "-q", "main")
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=env)[0] == 0
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", env=env)
    assert (code, data["phase"], data["merge"]) == (0, "done", git(project, "rev-parse", "dev")), data


def test_a_feature_called_a_spike_after_the_freeze_is_merged_all_the_same(cli, project: Path):
    """ticket.md stays open to edits. Read again at the end, it let the run end with a decision and its code on no shared branch."""
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    (project / ".factory" / "tickets" / "t1" / "ticket.md").write_text("---\nkind: spike\n---\n\nDo t1.\n", encoding="utf-8")
    code, data, _ = cli(lane, "land", "t1", "--session", "t1")
    assert (code, data["phase"], data["into"]) == (0, "done", "dev"), data
    assert git(project, "show", "dev:value.txt") == "new"


def test_a_remote_by_another_name_gets_the_branch_and_the_pull_request(cli, tmp_path: Path):
    """preflight asked origin and the push went there, in a clone whose one remote is called upstream."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    roomy(project)
    bare = server(project, "main")
    git(project, "remote", "rename", "origin", "upstream")
    session = ALONE["CLAUDE_CODE_SESSION_ID"]
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    assert cli(project, "begin", "t1", "--session", session, *ASK, env=ALONE)[0] == 0
    say_hello(cli, project, "t1", ALONE)
    head, branch = git(project, "rev-parse", "HEAD"), git(project, "branch", "--show-current")
    code, data, _ = cli(project, "land", "t1", "--session", session, "--remote", env={**ALONE, **fake_gh(tmp_path, head, GREEN)})
    assert (code, data["remote"], data["merge_ready"]) == (0, "upstream", True), data
    assert git(bare, "rev-parse", f"refs/heads/{branch}") == head
