"""Only a confirmed queue assignment may supply or satisfy a prerequisite."""

import signal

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
