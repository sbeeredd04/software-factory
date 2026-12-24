"""What checkout_in_use names must work as it stands: a lane that holds the set-up, and a begin that opens the run in it."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
from conftest import git
from test_first_run import repository, set_up
from test_trunk import A, ALONE, B, roomy, say_hello, server

TWO = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "host-b"}


def refused(cli, project: Path, *given: str, env: dict = B) -> list[str]:
    """What the refusal names: the commands that make the lane and go there, and begin."""
    code, data, _ = cli(project, "begin", "t2", "--session", "host-b", *given, env=env)
    assert (code, data["error"]["code"]) == (1, "checkout_in_use"), data
    found = re.search(r"run `(.+?)`, then `(factory .+)` there", data["error"]["message"], re.DOTALL)
    return list(found.groups())


def test_begin_works_in_the_lane_as_the_refusal_spells_it(cli, tmp_path: Path):
    """The ask is part of it, since the refused begin wrote no ticket; and so is the lane that was asked for."""
    project = repository(tmp_path / "my shop", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting", env=A)[0] == 0
    ask = "fix the \"hi\"; it's `rude`\nand $HOME is not a name"
    lane, again = refused(cli, project, "--ask", ask, "--lane", "full")
    assert subprocess.run(lane, shell=True, capture_output=True, check=False).returncode == 0, lane
    shown = subprocess.run(f"factory() {{ printf '%s\\0' \"$@\"; }}; {again}", shell=True, capture_output=True, text=True, check=True)
    place = project.parent / "my shop.lanes" / "t2"
    code, data, _ = cli(place, *shown.stdout.split("\0")[:-1], env=B)
    assert (code, data["lane"], data["branch"]) == (0, "full", "factory/t2"), data
    said = cli(project, "begin", "t2", "--session", "host-b", "--ask", ask, env=B)[1]["error"]["message"]
    assert f"so run `cd '{place.resolve()}' && factory begin t2 --session host-b --ask " in said, said  # the lane is there
    assert ask in (project / ".factory" / "tickets" / "t2" / "ticket.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("detached", [False, True], ids=["on the run's branch", "detached"])
def test_the_lane_is_cut_from_a_commit_that_holds_the_set_up(cli, tmp_path: Path, detached: bool):
    """The remote's dev is older than the commit of setup's files. An unattended session cannot repair a lane cut from it."""
    project = repository(tmp_path / "p", "main")
    server(project, "main")
    git(project, "push", "-q", "origin", "main:dev")
    set_up(cli, project)
    roomy(project)
    git(project, "push", "-q", "origin", "main")
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    assert cli(project, "begin", "t1", "--session", "s", "--ask", "fix the greeting", env=ALONE)[0] == 0
    (project / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(project, "commit", "-q", "-am", "wip: not verified")
    if detached:
        git(project, "switch", "-q", "--detach", "main")
    given = ("--ask", "fix the greeting again")
    lane, _again = refused(cli, project, *given, env=TWO)
    assert subprocess.run(lane, shell=True, capture_output=True, check=False).returncode == 0, lane
    place = project.parent / "p.lanes" / "t2"
    code, data, _ = cli(place, "begin", "t2", "--session", "host-b", *given, env=TWO)
    assert (code, data["base_sha"]) == (0, git(project, "rev-parse", "main")), data


def test_the_lane_starts_from_dev_where_dev_holds_the_set_up(cli, tmp_path: Path):
    """Not from the branch of the user's that the other session works on: landing would bring that along."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    git(project, "branch", "dev")
    git(project, "switch", "-q", "-c", "feat/mine")
    git(project, "commit", "-q", "--allow-empty", "-m", "feat: not finished")
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting", env=A)[1]["branch"] == "feat/mine"
    assert " dev && cd " in refused(cli, project, "--ask", "fix it")[0]


def test_the_lane_of_a_ticket_that_comes_after_another_holds_that_work(cli, tmp_path: Path):
    """begin names the first ticket's tip as the base, so a lane cut from dev would lack what it says it builds on."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    git(project, "branch", "dev")
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting so that it says hello", env=A)[0] == 0
    say_hello(cli, project, "t1", A)
    ticket = project / ".factory" / "tickets" / "t2" / "ticket.md"
    ticket.parent.mkdir(parents=True)
    ticket.write_text("---\nafter: [t1]\n---\n\nfix the greeting again\n", encoding="utf-8")
    lane, _again = refused(cli, project)
    assert f" {git(project, 'rev-parse', 'factory/t1')} && cd " in lane
