"""Direct asks can name prerequisites without going through a backlog."""

import shlex
import subprocess

import pytest

from conftest import git
from test_branch_state import HOST, comes_after, done, fast_lane
from test_land import integration
from test_lane_command import B, refused
from test_next import freeze, nxt
from test_queue import ticket
from test_queue_revision import ok


def error(project, cli, *args, **kwargs):
    code, data, _ = cli(project, *args, **kwargs)
    assert code == 1, data
    return data["error"]


BEGIN = ("begin", "t2", "--session", "h1")
ASK = ("--ask", "After t1, label the output.", "--lane", "full")


def test_a_pending_ask_survives_handoff_and_starts_on_the_sealed_commit(project, cli):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    failure = error(project, cli, *BEGIN, *ASK, "--after", "t1", env=HOST)
    assert failure["code"] == "queue_blocked"
    assert "local to the checkout" in failure["message"]
    assert "factory next --ticket t2" in failure["message"]
    assert "factory begin t2 --session h1" in failure["message"]
    path = project / ".factory/tickets/t2/ticket.md"
    saved = path.read_text()
    assert ASK[1] in saved and ok(project, cli, "ticket", "show", "t2")["after"] == ["t1"]
    assert error(project, cli, *BEGIN, env=HOST)["code"] == "queue_blocked"
    assert not (project / ".factory/runs/t2.json").exists()
    assert git(project, "branch", "--show-current") == "factory/t1"
    assert not git(project, "branch", "--list", "factory/t2")
    assert nxt(project, cli, "--session", "h1", env=HOST)["ticket"] == "t1"
    assert done(cli, project, "t1")["phase"] == "done"
    sealed = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "dev")
    assert nxt(project, cli)["ticket"] == "t2"
    result = ok(project, cli, *BEGIN, env=HOST)
    assert result["lane"] == "full" and not result["created_ticket"]
    assert result["base_sha"] == git(project, "rev-parse", "HEAD") == sealed
    assert error(project, cli, *BEGIN, *ASK, "--after", "other", env=HOST)["code"] == "invalid_after"
    assert not ok(project, cli, *BEGIN, env=HOST)["created_run"]
    assert path.read_text() == saved


def test_all_named_ids_block_but_prose_and_unrelated_work_do_not(project, cli):
    integration(cli, project)
    ticket(project, "a1", "Receipt", "Print the date.")
    ok(project, cli, "queue", "sync")
    args = (*BEGIN, *ASK, "--after", "missing", "--after", "a1")
    assert error(project, cli, *args)["code"] == "queue_blocked"
    assert ok(project, cli, "ticket", "show", "t2")["after"] == ["missing", "a1"]
    assert nxt(project, cli, "--ticket", "t2")["ticket"] == "a1"
    assert error(project, cli, *BEGIN, *ASK, "--after", "a1")["code"] == "invalid_after"
    assert "missing" in error(project, cli, *BEGIN)["message"]
    assert ok(project, cli, "begin", "t3", "--session", "h1", *ASK)["created_run"]
    assert ok(project, cli, "ticket", "show", "t3")["after"] == []


def test_existing_manual_ticket_cannot_bypass_its_dependencies(project, cli):
    integration(cli, project)
    comes_after(project, "t2", "missing")
    assert error(project, cli, *BEGIN)["code"] == "queue_blocked"
    assert not git(project, "branch", "--list", "factory/t2")


def test_after_is_only_for_new_asks_and_each_argument_is_one_id(project, cli):
    integration(cli, project)
    for dep in ("", "t2", "../file", "t1,t3", "t1\nkind: bug"):
        assert error(project, cli, *BEGIN, *ASK, "--after", dep)["code"] == "invalid_after"
    assert error(project, cli, *BEGIN, "--after", "t1")["code"] == "invalid_ask"
    assert not (project / ".factory/tickets/t2").exists()


@pytest.mark.parametrize("source", ["frozen", "queue"])
def test_existing_assignments_are_unchanged(project, cli, source):
    integration(cli, project)
    if source == "frozen":
        freeze(project, cli, "t2")
    else:
        ticket(project, "t2", "Receipt", "Print the date.")
        ok(project, cli, "queue", "sync")
    before = ok(project, cli, "ticket", "show", "t2")
    assert error(project, cli, *BEGIN, *ASK, "--after", "t1")["code"] == "invalid_after"
    assert ok(project, cli, "ticket", "show", "t2") == before
    assert not (project / ".factory/runs/t2.json").exists()


def test_checkout_retry_keeps_each_prerequisite(project, cli):
    integration(cli, project)
    fast_lane(cli, project, "t1")
    failure = error(project, cli, "begin", "t2", "--session", "host-b", *ASK, "--after", "t1", "--after", "t3", env=B)
    assert failure["code"] == "checkout_in_use"
    assert "--after t1 --after t3" in failure["message"]
    assert "worktree add" not in failure["message"]
    assert not (project / ".factory/tickets/t2").exists()


def test_busy_checkout_retry_starts_on_the_sealed_prerequisite(project, cli):
    integration(cli, project)
    assert done(cli, project, "t1")["phase"] == "done"
    sealed = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "dev")
    fast_lane(cli, project, "t3")
    (project / "a.txt").write_text("in progress\n")
    lane, retry = refused(cli, project, *ASK, "--after", "t1")
    assert not (project / ".factory/tickets/t2").exists()
    subprocess.run(lane, shell=True, capture_output=True, check=True)
    place = project.parent / f"{project.name}.lanes" / "t2"
    command, *arguments = shlex.split(retry)
    assert command == "factory"
    code, data, _ = cli(place, *arguments, env=B)
    assert code == 0, data
    assert data["base_sha"] == git(place, "rev-parse", "HEAD") == sealed
    assert ok(project, cli, "ticket", "show", "t2")["after"] == ["t1"]
    assert git(project, "branch", "--show-current") == "factory/t3"
    assert (project / "a.txt").read_text() == "in progress\n"


def test_a_failed_write_leaves_no_runnable_ticket_and_retry_can_record_it(project, cli):
    integration(cli, project)
    args = (*BEGIN, *ASK, "--after", "t1")
    fault = {"FACTORY_FAULT": "enospc:ticket.md"}
    assert error(project, cli, *args, env=fault)["code"] == "disk_full"
    assert not (project / ".factory/tickets/t2/ticket.md").exists()
    assert not git(project, "branch", "--list", "factory/t2")
    assert error(project, cli, *args)["code"] == "queue_blocked"


def test_concurrent_intake_cannot_overwrite_another_assignment(project, cli, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import begin
    from factory_cli.common import Context, FactoryError

    integration(cli, project)
    write = begin._write_ticket

    def competing_writer(*args):
        comes_after(project, "t2", "other")
        write(*args)

    monkeypatch.setattr(begin, "_write_ticket", competing_writer)
    with pytest.raises(FactoryError, match="t2"):
        begin.begin(Context(project, PLUGIN), "t2", "h1", "Add a label", None, None, None, ["t1"])
    assert ok(project, cli, "ticket", "show", "t2")["after"] == ["other"]


@pytest.mark.parametrize("contains", [True, False])
def test_continuing_a_teammates_ticket_preserves_named_work(cli, project, tmp_path, contains):
    other, previous = _peer_branch(cli, project, tmp_path, contains)
    code, result, _ = cli(project, *BEGIN, *ASK, "--after", "t1", env=HOST)
    if contains:
        assert code == 0 and result["base_sha"] == git(project, "rev-parse", "HEAD") == previous
        assert result["builds_on"][0]["ticket"] == "t1"
    else:
        assert code == 1 and result["error"]["code"] == "after_apart"
        assert "t1" in result["error"]["message"]
        assert not (project / ".factory/runs/t2.json").exists()
        assert git(project, "branch", "--show-current") == "dev"
        assert not git(project, "branch", "--list", "factory/t2")
    assert git(other, "rev-parse", "HEAD") == previous


def _peer_branch(cli, project, tmp_path, contains):
    integration(cli, project)
    assert done(cli, project, "t1")["phase"] == "done"
    parent = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", "dev")
    other = tmp_path / "teammate"
    git(tmp_path, "clone", "--no-local", "-q", str(project), str(other))
    git(other, "config", "user.name", "Teammate")
    git(other, "config", "user.email", "teammate@example.invalid")
    git(other, "switch", "-qc", "factory/t2", parent if contains else "dev")
    (other / "notes.md").write_text("Label layout\n")
    git(other, "add", "notes.md")
    git(other, "commit", "-qm", "Start the label")
    previous = git(other, "rev-parse", "HEAD")
    git(project, "remote", "add", "origin", str(other))
    return other, previous


@pytest.mark.parametrize("fetched", [True, False])
@pytest.mark.parametrize("contains", [True, False])
def test_busy_retry_respects_the_teammate_branch(cli, project, tmp_path, contains, fetched):
    other, previous = _peer_branch(cli, project, tmp_path, contains)
    if fetched:
        git(project, "fetch", "-q", "origin", "refs/heads/factory/t2:refs/remotes/origin/factory/t2")
    fast_lane(cli, project, "t3")
    assert bool(git(project, "branch", "-r", "--list", "origin/factory/t2")) == fetched
    (project / "a.txt").write_text("in progress\n")
    original = git(project, "rev-parse", "HEAD")
    lane, retry = refused(cli, project, *ASK, "--after", "t1")
    subprocess.run(lane, shell=True, capture_output=True, check=True)
    place = project.parent / f"{project.name}.lanes" / "t2"
    command, *arguments = shlex.split(retry)
    assert command == "factory"
    code, data, _ = cli(place, *arguments, env=B)
    assert git(other, "rev-parse", "HEAD") == previous
    assert git(project, "branch", "--show-current") == "factory/t3"
    assert git(project, "rev-parse", "HEAD") == original
    assert (project / "a.txt").read_text() == "in progress\n"
    if contains:
        assert code == 0, data
        assert data["base_sha"] == git(place, "rev-parse", "HEAD") == previous
        assert data["builds_on"][0]["ticket"] == "t1"
    else:
        assert code == 1 and data["error"]["code"] == "after_apart", data
        assert not (project / ".factory/runs/t2.json").exists()


def test_a_request_shared_during_lane_setup_keeps_its_prerequisite(project, cli):
    integration(cli, project)
    fast_lane(cli, project, "t3")
    lane, retry = refused(cli, project, *ASK)
    subprocess.run(lane, shell=True, capture_output=True, check=True)
    place = project.parent / f"{project.name}.lanes" / "t2"
    source = ticket(project, "t2", "Label", "Add a label.", "after: [t1]\n")
    before = source.read_bytes()
    command, *arguments = shlex.split(retry)
    assert command == "factory"
    assert error(place, cli, *arguments, env=B)["code"] == "queue_hold"
    assert not git(project, "branch", "--list", "factory/t2")
    assert not (project / ".factory/tickets/t2/ticket.md").exists()
    assert not (project / ".factory/runs/t2.json").exists()
    assert git(project, "branch", "--show-current") == "factory/t3"
    assert source.read_bytes() == before
    ok(project, cli, "queue", "sync")
    assert ok(project, cli, "ticket", "show", "t2")["after"] == ["t1"]
    assert error(place, cli, "begin", "t2", "--session", "host-b", env=B)["code"] == "queue_blocked"
