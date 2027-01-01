"""Only a confirmed queue assignment may supply or satisfy a prerequisite."""

import signal

from conftest import git
from test_first_run import change_and_finish, repository, set_up
from test_next import nxt
from test_queue import ticket
from test_queue_revision import ok


def test_a_completed_local_job_cannot_satisfy_a_colliding_queue_dependency(tmp_path, cli):
    project = repository(tmp_path / "shop", "main")
    set_up(cli, project)
    ok(project, cli, "begin", "t1", "--session", "s", "--branch", "factory/greeting",
       "--ask", "Change the greeting to hello.", "--lane", "fast")
    assert change_and_finish(cli, project)["phase"] == "done"

    ticket(project, "t1", "Sizes", "Calculate parcel size.")
    ticket(project, "t2", "Postage", "Price parcels by size.", "after: [t1]\n")
    ticket(project, "t3", "Hours", "Display opening hours.")
    ok(project, cli, "queue", "sync")
    assert [i["id"] for i in ok(project, cli, "queue", "show")["inbox"]] == ["t1"]
    assert nxt(project, cli, "--ticket", "t2")["ticket"] is None
    assert nxt(project, cli)["ticket"] == "t3"
    assert cli(project, "queue", "claim", "t2")[0] == 1
    assert cli(project, "begin", "t2", "--session", "fresh", "--lane", "fast")[0] == 1


def test_focused_selection_ignores_obsolete_edges_before_retry(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "p1", "Packaging", "Count boxes.")
    ok(project, cli, "queue", "sync")
    ticket(project, "a1", "Order", "Pack the order.", "after: [p1]\n")
    fault = {"FACTORY_FAULT": "kill:.factory/queue/state.json"}
    assert cli(project, "queue", "sync", env=fault)[0] == -signal.SIGKILL
    assert "after: [p1]" in (project / ".factory/tickets/a1/ticket.md").read_text()

    ticket(project, "a1", "Order", "Record the pickup instead.")
    assert nxt(project, cli, "--ticket", "a1")["ticket"] is None
    assert nxt(project, cli)["ticket"] == "p1"
    ok(project, cli, "queue", "sync")
    assert nxt(project, cli, "--ticket", "a1")["ticket"] == "a1"


def test_ready_sibling_survives_an_interrupted_dependency(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Stock", "Count boxes.")
    ticket(project, "batch", "Dispatch", "Ship boxes.", "after: [a1, z1]\n")
    ok(project, cli, "queue", "sync")
    ticket(project, "z1", "Pickup", "Select the collection point.")
    fault = {"FACTORY_FAULT": "kill:.factory/queue/state.json"}
    assert cli(project, "queue", "sync", env=fault)[0] == -signal.SIGKILL
    assert nxt(project, cli, "--ticket", "batch")["ticket"] == "a1"
    assert cli(project, "queue", "claim", "batch")[0] == 1
    ticket(project, "z1", "Pickup", "Select the collection point.", "labels: [needs-human]\n")
    ok(project, cli, "queue", "sync")
    assert nxt(project, cli, "--ticket", "batch")["ticket"] == "a1"
    assert cli(project, "queue", "claim", "batch")[0] == 1


def test_a_new_direct_ask_cannot_replace_a_shared_request_before_sync(project, cli):
    source = ticket(project, "order", "Postage", "Print the rate.", "id: label\nafter: [rates]\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Share the print request")
    ok(project, cli, "setup", "--portable", "--commit")
    original = source.read_bytes()
    start = ("begin", "label", "--session", "fresh", "--ask", "Print the rate.")
    for options in ((), ("--after", "other")):
        code, data, _ = cli(project, *start, *options)
        assert code == 1 and data["error"]["code"] == "queue_hold", data
        assert "queue sync" in data["error"]["message"]
    assert not (project / ".factory/tickets/label/ticket.md").exists()
    assert not (project / ".factory/runs/label.json").exists()
    assert not git(project, "branch", "--list", "factory/label")
    assert not (project / ".factory/queue/state.json").exists()
    assert source.read_bytes() == original
    ok(project, cli, "queue", "sync")
    assert ok(project, cli, "ticket", "show", "label")["after"] == ["rates"]
    assert cli(project, *start)[1]["error"]["code"] == "queue_blocked"


def test_unrelated_direct_work_can_start_without_importing_the_queue(project, cli):
    ticket(project, "order", "Postage", "Print the rate.", "id: label\nafter: [rates]\n")
    ok(project, cli, "setup", "--portable", "--commit")
    assert ok(project, cli, "begin", "order", "--session", "fresh", "--ask", "Fix receipt order.")["created_run"]
    assert not (project / ".factory/tickets/label/ticket.md").exists()
    assert not (project / ".factory/queue/state.json").exists()


def test_queue_id_alias_follows_the_ticket_volume(project, cli):
    ticket(project, "plan", "Print", "Print the rate.", "id: Label\nafter: [rates]\n")
    ok(project, cli, "setup", "--portable", "--commit")
    root = project / ".factory/tickets"
    alias = root.with_name("TICKETS")
    code, result, _ = cli(project, "begin", "label", "--session", "fresh", "--ask", "Fix order.")
    if alias.is_dir() and alias.samefile(root):
        assert code == 1 and result["error"]["code"] == "queue_hold", result
        assert not (root / "Label/ticket.md").exists()
        assert not git(project, "branch", "--list", "factory/label")
    else:
        assert code == 0 and result["created_run"], result
