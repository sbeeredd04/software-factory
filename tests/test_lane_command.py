"""What checkout_in_use names must work as it stands: a lane that holds the set-up, and a begin that opens the run in it."""

from __future__ import annotations

import re
import shlex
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


def test_busy_retry_keeps_the_requested_branch_commit_and_context(cli, tmp_path):
    project = repository(tmp_path / "busy shop", "main")
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "base")
    git(project, "commit", "-q", "--allow-empty", "-m", "approved base")
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "main")
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting", env=A)[0] == 0
    branch = "feat/it's-$HOME"
    lane, retry = refused(cli, project, "--ask", "fix the display", "--lane", "high",
                          "--branch", branch, "--base-sha", base, "--context")
    subprocess.run(lane, shell=True, capture_output=True, check=True)
    shown = subprocess.run(f"factory() {{ printf '%s\\0' \"$@\"; }}; {retry}", shell=True, capture_output=True, text=True, check=True)
    place = project.parent / "busy shop.lanes" / "t2"
    code, data, _ = cli(place, *shown.stdout.split("\0")[:-1], env=B)
    assert code == 0, data
    assert (data["branch"], data["base_sha"], data["lane"]) == (branch, base, "high")
    assert "context" in data and git(place, "rev-parse", "HEAD") == base
    assert git(project, "branch", "--show-current") == "factory/t1"


def test_busy_retry_follows_the_requested_checkout_and_waits_for_prerequisites(cli, tmp_path):
    project = repository(tmp_path / "busy", "main")
    set_up(cli, project)
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix greeting", env=A)[0] == 0
    other = tmp_path / "other desk"
    git(project, "worktree", "add", "-q", "-b", "feat/report", str(other), "main")

    def hint(*args):
        code, data, _ = cli(project, "begin", "t2", "--session", "host-b", "--ask", "fix report", *args, env=B)
        assert code == 1 and data["error"]["code"] == "checkout_in_use"
        return data["error"]["message"]

    options = ("--branch", "feat/report", "--context")
    linked = hint(*options)
    assert f"cd '{other.resolve()}' && factory begin t2" in linked
    assert "--branch feat/report" in linked and "--context" in linked
    waiting = hint(*options, "--after", "t1")
    assert "wait for t1" in waiting and "--branch feat/report --after t1" in waiting
    same = hint("--branch", "factory/t1")
    assert "wait until" in same and "worktree add" not in same
    for args in (("--branch", "@{-1}"), ("--branch", "main"), ("--base-sha", "HEAD"), ("--base-sha", "0" * 40)):
        message = hint(*args)
        assert "worktree add" not in message and "factory begin t2" not in message
    assert not (project / ".factory/tickets/t2").exists()


def test_retry_checks_a_supplied_base_against_the_existing_run(cli, tmp_path):
    project = repository(tmp_path / "mail", "main")
    set_up(cli, project)
    base = git(project, "rev-parse", "HEAD")
    other = tmp_path / "owner"
    git(project, "worktree", "add", "-q", "--detach", str(other), base)
    resume = ("begin", "t2", "--session", "host-b")
    assert cli(other, *resume, "--ask", "fix the display", env=B)[0] == 0
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix the greeting", env=A)[0] == 0
    git(project, "commit", "-q", "--allow-empty", "-m", "independent work")
    later = git(project, "rev-parse", "HEAD")

    def busy(sha):
        code, data, _ = cli(project, *resume, "--base-sha", sha, env=B)
        assert code == 1 and data["error"]["code"] == "checkout_in_use"
        return data["error"]["message"]

    assert "--base-sha" in busy(base[:12]) and "factory begin t2" in busy(base)
    message = busy(later)
    assert "review" in message and "factory begin t2" not in message
    code, data, _ = cli(other, *resume, "--base-sha", later, env=B)
    assert code == 1 and data["error"]["code"] == "branch_base_mismatch"
    code, data, _ = cli(other, *resume, "--base-sha", base[:12], env=B)
    assert code == 0 and data["base_sha"] == base
    assert git(other, "rev-parse", "HEAD") == base
    assert git(project, "rev-parse", "HEAD") == later


def test_busy_retry_rechecks_a_branch_created_after_the_hint(cli, tmp_path):
    project = repository(tmp_path / "market", "main")
    set_up(cli, project)
    git(project, "switch", "-qc", "review")
    git(project, "commit", "-qm", "reviewed start", "--allow-empty")
    pin = git(project, "rev-parse", "HEAD")
    git(project, "commit", "-qm", "more work", "--allow-empty")
    tip = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "main")
    assert cli(project, "begin", "t1", "--session", "host-a", "--ask", "fix greeting", env=A)[0] == 0
    branch = "feature/labels"
    lane, retry = refused(cli, project, "--ask", "fix labels", "--branch", branch, "--base-sha", pin)
    subprocess.run(lane, shell=True, capture_output=True, check=True)
    place = project.parent / "market.lanes" / "t2"
    start = git(place, "rev-parse", "HEAD")
    args = shlex.split(retry)[1:]
    git(project, "branch", branch, "main")
    code, data, _ = cli(place, *args, env=B)
    assert code == 1 and data["error"]["code"] == "branch_base_mismatch", data
    assert git(place, "rev-parse", "HEAD") == start and not git(place, "branch", "--show-current")
    assert git(project, "rev-parse", branch) == git(project, "rev-parse", "main")
    assert not (project / ".factory/tickets/t2").exists()
    assert not (project / ".factory/runs/t2.json").exists()
    assert not (project / ".factory/runs/t2.lock").exists()
    git(project, "branch", "-f", branch, tip)
    code, data, _ = cli(place, *args, env=B)
    assert code == 0 and data["base_sha"] == pin and data["branch"] == branch, data
    assert git(place, "rev-parse", "HEAD") == tip


def test_explicit_base_on_the_current_branch_must_be_present_before_saving_the_ask(cli, tmp_path):
    project = repository(tmp_path / "post", "main")
    set_up(cli, project)
    base = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-qc", "sibling")
    git(project, "commit", "-qm", "unrelated", "--allow-empty")
    other = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-qc", "feature/post", "main")
    git(project, "commit", "-qm", "reviewed work", "--allow-empty")
    args = ("begin", "post", "--session", "host-b", "--ask", "fix post", "--base-sha")
    code, data, _ = cli(project, *args, other[:12], "--after", "missing", env=B)
    assert code == 1 and data["error"]["code"] == "branch_base_mismatch", data
    assert not (project / ".factory/tickets/post").exists()
    code, data, _ = cli(project, *args, base[:12].upper(), env=B)
    assert code == 0 and data["base_sha"] == base and data["branch"] == "feature/post", data
