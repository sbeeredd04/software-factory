"""The files that the kernel writes itself are nobody's change: its state under .factory/, and the status line that it
writes into a backlog file on the director's grant."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_first_run import APP, TEST, change_and_finish, repository, set_up
from test_folder_project import app  # noqa: F401 (a fixture)
from test_land import finish, integration, land, start
from test_lean import TICKET, setup_committed
from test_queue import grant_writeback, ticket
from test_stop_continue import ALONE, HOST, QUESTION, own, stop
from test_tier import write_lines
from test_trunk import server

STATE = ".factory/queue/state.json"


@pytest.mark.parametrize("held", ["untracked", "tracked"])
def test_a_long_queue_does_not_raise_the_tier_nor_let_an_unattended_turn_end_on_a_question(cli, project: Path, held: str):
    """A project from before set-up ignored queue/: 30 tickets in the queue made a small change tier high."""
    setup_committed(cli, project)
    (project / ".factory" / ".gitignore").write_text("runs/\ncache/\nautopilot/\n", encoding="utf-8")
    write_lines(project / STATE, 3)
    git(project, "add", ".factory/.gitignore", *([STATE] if held == "tracked" else []))
    git(project, "commit", "-q", "-m", "an older set-up")
    own(cli, project)
    write_lines(project / STATE, 700)
    write_lines(project / ".factory" / "features.json", 700)
    data = cli(project, "tier", TICKET)[1]
    assert (data["tier"], data["reasons"]) == ("low", ["0 lines changed in 0 files, at most tier.medium_lines 150"])
    assert stop(cli, project, QUESTION, env=ALONE, host=HOST)["decision"] == "block"


def test_set_up_has_git_ignore_the_queue_also_in_an_older_project(cli, project: Path):
    setup_committed(cli, project)
    (project / ".factory" / ".gitignore").write_text("runs/\ncache/\nautopilot/\nmine/\n", encoding="utf-8")
    assert cli(project, "setup")[0] == 0
    write_lines(project / STATE, 3)
    assert ".factory/queue" not in git(project, "status", "--short", "--untracked-files=all")


def queued(cli, project: Path, *names: str) -> None:
    """Backlog tickets that are committed and imported, with the grant to write their status back."""
    for name in names:
        path = ticket(project, name, f"Fix {name}", f"Do {name}.", f"id: {name}\n")
        if name == "t-2":
            path.rename(path.with_name("the second.md"))
    grant_writeback(project)
    git(project, "add", "backlog", ".factory/authority.toml")
    git(project, "commit", "-q", "-m", "chore: the backlog")
    assert cli(project, "queue", "sync")[0] == 0


def begin(cli, project: Path, name: str = "t1", *more: str) -> tuple[int, dict]:
    return cli(project, "begin", name, "--session", "s", "--lane", "fast", *more, env={"CLAUDE_CODE_SESSION_ID": HOST})[:2]


def status(cli, project: Path, name: str, state: str) -> None:
    code, data, _ = cli(project, "queue", "status", name, state, "--session", "s")
    assert (code, data["written_back"]) == (0, True), data


def line(project: Path, name: str) -> str:
    return next(text for text in (project / "backlog" / f"{name}.md").read_text(encoding="utf-8").splitlines() if text.startswith("status:"))


@pytest.fixture(params=["the project", "a folder of the repository"])
def shop(request, cli, tmp_path: Path) -> Path:
    if request.param == "the project":
        project = repository(tmp_path / "p", "main")
        set_up(cli, project)
        return project
    return request.getfixturevalue("app")


def test_a_status_line_of_the_kernel_is_nobodys_change(cli, shop: Path):
    """seal asked for the director's backlog file on the run's branch, and begin refused the next ticket for it."""
    queued(cli, shop, "t1", "t-2")
    assert cli(shop, "queue", "claim", "t1")[1]["written_back"] is True
    assert begin(cli, shop)[0] == 0
    status(cli, shop, "t1", "in progress")
    assert stop(cli, shop, QUESTION) is None  # nothing was changed yet, so the answer is the director's
    assert change_and_finish(cli, shop)["phase"] == "done"
    status(cli, shop, "t1", "merge-ready")
    code, data = begin(cli, shop, "t-2")
    assert (code, data["branch"]) == (0, "factory/t-2"), data
    assert line(shop, "t1") == "status: merge-ready"
    status(cli, shop, "t-2", "in progress")
    assert cli(shop, "tier", "t-2")[1]["reasons"][0].startswith("0 lines changed in 0 files")
    git(shop, "switch", "-q", "--detach")
    assert begin(cli, shop, "t1")[0] == 0 and line(shop, "the second") == "status: in progress"


@pytest.mark.parametrize("ticket_file", ["committed on the run's branch", "in the tree"])
def test_the_status_line_follows_the_checkout_to_a_branch_that_has_another_one(cli, tmp_path: Path, ticket_file: str):
    """The agent took the line into its commit, and the shared branch has none: git refuses such a switch."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    queued(cli, project, "t1", "t2")
    assert begin(cli, project)[0] == 0
    status(cli, project, "t1", "in progress")
    if ticket_file != "in the tree":
        git(project, "add", "backlog")
    assert change_and_finish(cli, project)["phase"] == "done"
    status(cli, project, "t1", "merge-ready")
    git(project, "branch", "-q", "other", "main")
    code, data = begin(cli, project, "t2", "--branch", "other")
    assert (code, data["branch"], line(project, "t1")) == (0, "other", "status: merge-ready"), data
    assert git(project, "status", "--short", "--", "backlog") == "M backlog/t1.md"


def test_a_pass_holds_when_only_the_status_line_moves_on(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    queued(cli, project, "t1")
    assert begin(cli, project)[0] == 0
    (project / "app.py").write_text(APP.replace("hi ", "hello "), encoding="utf-8")
    (project / "test_app.py").write_text(TEST % "hello", encoding="utf-8")
    status(cli, project, "t1", "in progress")
    data = cli(project, "verify", "t1", "--session", "s")[1]
    assert (data["verdict"], data["reasons"]) == ("pass", ["4 lines changed in 2 files, at most tier.medium_lines 150"]), data
    git(project, "commit", "-q", "-a", "-m", "fix: say hello, and the line")
    status(cli, project, "t1", "pr open")
    assert cli(project, "seal", "t1", "--session", "s")[1]["phase"] == "done"


@pytest.mark.parametrize("edit", [("Do t1.", "Do t1 and more."), ("title: Fix t1", "title: Fix t1 now"), ("\n---\n\n", "\npriority: 1\n---\n\n"),
                                  ("status: claimed", "status: a word of my own")])
def test_any_other_change_of_a_backlog_file_still_counts(cli, tmp_path: Path, edit: tuple[str, str]):
    """The text of a ticket that a run rewrites is its work, also beside a status line of the kernel's."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    queued(cli, project, "t1")
    assert cli(project, "queue", "claim", "t1")[0] == 0
    assert begin(cli, project)[0] == 0
    path = project / "backlog" / "t1.md"
    path.write_text(path.read_text(encoding="utf-8").replace(*edit), encoding="utf-8")
    said = change_and_finish(cli, project)
    assert said["error"]["code"] == "uncommitted" and "backlog/t1.md" in said["error"]["message"], said


def test_a_status_line_that_the_kernel_never_wrote_counts(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    queued(cli, project, "t1", "t2")
    assert begin(cli, project)[0] == 0
    path = project / "backlog" / "t2.md"
    path.write_text(path.read_text(encoding="utf-8").replace("status: open", "status: parked"), encoding="utf-8")
    assert "backlog/t2.md" in change_and_finish(cli, project)["error"]["message"]


def test_a_lane_that_brings_a_status_line_lands_beside_the_one_in_the_checkout(cli, project: Path):
    """git merges nothing over an edited file."""
    integration(cli, project)
    queued(cli, project, "t1")
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    assert cli(lane, "run", "advance", "t1", "build", "--session", "t1")[0] == 0
    assert cli(project, "queue", "claim", "t1")[1]["written_back"] is True
    assert cli(lane, "queue", "status", "t1", "in progress", "--session", "t1")[1]["written_back"] is True
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    assert "backlog/t1.md" in git(lane, "show", "--name-only", "--format=")
    code, data = land(cli, lane, "t1")
    assert (code, data.get("landed")) == (0, True), data
    assert line(project, "t1") == "status: claimed"


def test_a_run_starts_from_the_servers_tip_beside_a_status_line(cli, tmp_path: Path):
    """A shared branch with an edit of its own starts from where it stands. The kernel's line is no such edit."""
    project = repository(tmp_path / "p", "main")
    set_up(cli, project)
    queued(cli, project, "t1")
    git(project, "commit", "-q", "--allow-empty", "-m", "newer")
    server(project, "main")
    newer = git(project, "rev-parse", "HEAD")
    git(project, "reset", "-q", "--hard", "HEAD~1")
    assert cli(project, "queue", "claim", "t1")[0] == 0
    assert begin(cli, project)[1]["base_sha"] == newer


def test_the_status_line_keeps_the_line_ends_of_the_file(cli, project: Path):
    queued(cli, project, "t1")
    path = project / "backlog" / "t1.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    before = path.read_bytes()
    assert cli(project, "queue", "claim", "t1")[0] == 0
    assert path.read_bytes() == before.replace(b"status: open", b"status: claimed")
