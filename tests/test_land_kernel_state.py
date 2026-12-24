"""land refuses a lane whose commits change the kernel's or the director's files under .factory/ (round 3)."""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import git
from test_first_run import repository, set_up
from test_land import TIMEOUT, finish, integration, start
from test_land_remote import GREEN, fake_gh
from test_trunk import ALONE, begin, roomy, say_hello, server

GRANTS = ".factory/authority.toml"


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


def carry(project: Path, where: Path, message: str, files: dict[str, str]) -> None:
    for name, text in files.items():
        (where / name).write_text(text, encoding="utf-8")
        git(where, "add", "-f", name)
    git(where, "commit", "-q", "-m", message)


def test_what_the_director_committed_on_main_is_not_the_lanes(cli, tmp_path: Path):
    """main holds the grants and a file with a secret's name, dev on the server does not. Every run cut from main was refused
    for commits that are not its own."""
    project = repository(tmp_path / "p", "main")
    server(project, "main")
    git(project, "push", "-q", "origin", "main:dev")
    set_up(cli, project)
    roomy(project)
    carry(project, project, "chore: the director's", {GRANTS: "[authority]\nmerge_integration = false\n", "fixture.pem": "no key\n"})
    git(project, "push", "-q", "origin", "main")
    assert cli(project, "preflight", env=ALONE)[1]["ok"]
    assert begin(cli, project, ALONE)[0] == 0
    say_hello(cli, project, "t1", ALONE)
    env = {**ALONE, **fake_gh(tmp_path, git(project, "rev-parse", "HEAD"), GREEN)}
    code, data, _ = cli(project, "land", "t1", "--session", "s", "--remote", env=env)
    assert (code, data["pr"], data["into"]) == (0, 7, "dev"), data


def test_grants_that_dev_changed_are_not_the_lanes_after_a_conflict(cli, project):
    """The two sides cannot be joined to compare with, so the change starts where the run was cut."""
    integration(cli, project)
    carry(project, project, "chore: on another line", {"a.txt": "other\n"})
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    git(project, "reset", "-q", "--hard", "HEAD~1")  # so dev does not hold what the lane was cut from
    carry(project, project, "chore: grants", {GRANTS: "[authority]\nmerge_integration = true\n", "a.txt": "dev\n"})
    carry(project, lane, "feat: mine", {"a.txt": "lane\n", "value.txt": "new\n"})
    git(lane, "merge", "-q", "-s", "ours", "--no-commit", "dev")
    git(lane, "checkout", "dev", "--", GRANTS)
    git(lane, "commit", "-q", "-m", "merge dev")
    finish(cli, lane, "t1", {"value.txt": "new\n"}, commit=False)
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert (code, data["phase"]) == (0, "done"), data


def test_a_lane_that_builds_on_a_run_refused_for_the_grants_is_refused_too(cli, project):
    """Nobody landed that work, so nobody answered for it: a second ticket on top does not carry it in."""
    integration(cli, project)
    one = start(cli, project, "t1", "grep -qx new value.txt")
    finish(cli, one, "t1", {"value.txt": "new\n", GRANTS: "[authority]\nmerge_integration = true\n"}, commit=False)
    git(one, "add", "-f", "value.txt", GRANTS)
    git(one, "commit", "-q", "-m", "feat: t1")
    two = start(cli, project, "t2", "grep -qx two two.txt")
    git(two, "merge", "-q", "--ff-only", "factory/t1")
    finish(cli, two, "t2", {"two.txt": "two\n"})
    code, data, _ = cli(two, "land", "t2", "--session", "t2", *TIMEOUT)
    assert (code, data["error"]["code"]) == (1, "kernel_state_in_lane") and GRANTS in data["error"]["message"], data


def test_grants_committed_in_the_lane_before_begin_are_the_lanes(cli, project):
    """The run is cut from that commit, but no shared branch holds it, so the merge would put it in force unseen."""
    integration(cli, project)
    lane = project.parent / "lane-t1"
    git(project, "worktree", "add", "-q", "-b", "factory/t1", str(lane), "dev")
    carry(project, lane, "chore: grants", {GRANTS: "[authority]\nmerge_integration = true\n"})
    assert cli(lane, "begin", "t1", "--session", "t1", "--ask", "Do t1.")[0] == 0
    folder = project / ".factory" / "tickets" / "t1" / "examples"
    folder.mkdir(parents=True)
    (folder / "accept-it.sh").write_text("# run: grep -qx new value.txt\n", encoding="utf-8")
    (folder / "NO_REJECT.md").write_text("Nothing to refuse.\n", encoding="utf-8")
    assert cli(lane, "freeze", "t1")[0] == 0
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", *TIMEOUT)
    assert (code, data["error"]["code"]) == (1, "kernel_state_in_lane") and not (project / GRANTS).exists(), data
