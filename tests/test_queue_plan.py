"""A shared request can require plan review without conveying approval."""

import pytest

from conftest import git
from test_first_run import change_and_finish, repository, set_up
from test_plan_approval import PLAN, move, propose, refused
from test_queue import classes, ticket
from test_queue_revision import ok
from test_runs import S, T, advance, start


def test_review_lasts_through_a_new_checkout_and_the_dependency(cli, tmp_path):
    sender = repository(tmp_path / "desk", "main")
    ticket(sender, T, "Packs", PLAN, "kind: bug\nreview: high\nafter: [t1]\n")
    git(sender, "add", "backlog")
    git(sender, "commit", "-qm", "Share the request")
    project = tmp_path / "worker"
    git(tmp_path, "clone", "--no-local", "-q", str(sender), str(project))
    git(project, "remote", "remove", "origin")
    git(project, "config", "user.name", "Test")
    git(project, "config", "user.email", "test@example.invalid")
    set_up(cli, project)
    ok(project, cli, "queue", "sync")
    begin = ("begin", T, "--session", S)
    assert cli(project, *begin, "--lane", "fast")[1]["error"]["code"] == "queue_blocked"
    ok(project, cli, "begin", "t1", "--session", "s", "--ask", "Fix greeting.", "--lane", "fast")
    assert change_and_finish(cli, project)["phase"] == "done"
    sealed = git(project, "rev-parse", "HEAD")
    opened = ok(project, cli, *begin)
    assert opened["base_sha"] == sealed
    assert (opened["lane"], opened["phase"], opened["approval_required"]) == ("high", "plan", True)
    assert ok(project, cli, "ticket", "show", T)["review"] == "high"
    refused(cli, project, "build", "--detail", PLAN)
    key = propose(cli, project)
    ok(project, cli, "run", "release", T, "--session", S)
    ok(project, cli, "run", "claim", T, "--session", "relief")
    ok(project, cli, "run", "advance", T, "ground", "--session", "relief", "--approve-plan", key)
    resumed = ok(project, cli, "begin", T, "--session", "relief", "--lane", "fast")
    assert resumed["phase"] == "plan" and resumed["lane"] == "high" and not resumed["approval_required"]
    refused(cli, project, "build", "--detail", PLAN + " and repack", session="relief")
    assert ok(project, cli, "run", "advance", T, "build", "--session", "relief", "--detail", PLAN)["phase"] == "build"


@pytest.mark.parametrize("lane", ["fast", "full"])
def test_a_lane_override_cannot_drop_review(cli, project, lane):
    ticket(project, T, "Packs", PLAN + "\nlane: fast", "review: high\n")
    ok(project, cli, "setup", "--portable", "--commit")
    ok(project, cli, "queue", "sync")
    opened = ok(project, cli, "begin", T, "--session", S, "--lane", lane, "--ask", "lane: fast")
    assert (opened["lane"], opened["tier"], opened["phase"], opened["approval_required"]) == ("high", "high", "plan", True)
    refused(cli, project, "build", "--detail", PLAN)


def test_review_is_enforced_on_run_create_without_begin(cli, project):
    ticket(project, T, "Packs", PLAN, "review: high\n")
    ok(project, cli, "setup", "--portable", "--commit")
    base = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", base)
    assert code == 1 and data["error"]["code"] == "queue_hold", data
    ok(project, cli, "queue", "sync")
    start(cli, project)
    assert advance(cli, project, "plan")[1]["tier"] == "high"
    refused(cli, project, "build", "--detail", PLAN)


def test_a_new_review_requirement_stops_an_open_plan(cli, project):
    source = ticket(project, T, "Packs", PLAN)
    ok(project, cli, "setup", "--portable", "--commit")
    ok(project, cli, "queue", "sync")
    ok(project, cli, "begin", T, "--session", S)
    source.write_text(source.read_text().replace("status: open", "status: open\nreview: high"))
    code, data, _ = move(cli, project, "build", "--detail", PLAN)
    assert code == 1 and data["error"]["code"] == "queue_hold", data
    assert classes(ok(project, cli, "queue", "sync")) == {T: "needs-human"}
    assert move(cli, project, "build", "--detail", PLAN)[0] == 1


def test_no_authority_from_prose_or_high_tier(cli, project):
    ticket(project, T, "Packs", PLAN + "\nreview: high\nlane: high")
    ticket(project, "hold", "Counters", "Count manually.", "tier: high\nreview: high\n")
    ok(project, cli, "setup", "--portable", "--commit")
    assert classes(ok(project, cli, "queue", "sync")) == {T: "workable", "hold": "needs-human"}
    assert not (project / ".factory/tickets/hold/ticket.md").exists()
    assert ok(project, cli, "begin", T, "--session", S, "--lane", "fast")["tier"] == "low"


@pytest.mark.parametrize("resync", [False, True])
def test_a_copied_ticket_with_no_queue_index_cannot_lose_new_review(cli, tmp_path, resync):
    sender = repository(tmp_path / "sender", "main")
    ok(sender, cli, "setup", "--portable", "--commit")
    source = ticket(sender, T, "Boxes", "Adjust box count.")
    ticket(sender, "spare", "Hours", "Fix opening time.")
    ok(sender, cli, "queue", "sync")
    source.write_text(source.read_text().replace("status: open", "review: high"))
    git(sender, "add", "-f", "backlog", f".factory/tickets/{T}/ticket.md", ".factory/tickets/spare/ticket.md")
    git(sender, "commit", "-qm", "Require review after the first import")
    local = tmp_path / "local"
    git(tmp_path, "clone", "-q", "--no-local", str(sender), str(local))
    git(local, "remote", "remove", "origin")
    git(local, "config", "user.name", "Editor")
    git(local, "config", "user.email", "editor@example.invalid")
    ok(local, cli, "setup", "--portable")
    assert not (local / ".factory/queue/state.json").exists()
    if resync:
        ok(local, cli, "queue", "sync")
    assert ok(local, cli, "next", "--ticket", T)["ticket"] is None
    assert cli(local, "begin", T, "--session", S, "--lane", "fast")[1]["error"]["code"] == "queue_hold"
    assert not (local / f".factory/runs/{T}.json").exists()
    alias = local / ".factory/tickets" / T.swapcase()
    if alias.is_dir() and alias.samefile(local / ".factory/tickets" / T):
        code, reply, _ = cli(local, "begin", T.swapcase(), "--session", S, "--lane", "fast")
        assert code == 1 and reply["error"]["code"] == "queue_hold"
    assert ok(local, cli, "begin", "spare", "--session", S, "--lane", "fast")["phase"] == "build"
