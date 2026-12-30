"""A lost queue update must not turn a generated ticket into a local assignment."""

import signal

import pytest

from test_first_run import repository
from test_next import commit_all, nxt
from test_queue import state, ticket
from test_queue_revision import ok


def interrupt(project, cli):
    index = project / ".factory/queue/state.json"
    before = index.read_bytes() if index.exists() else None
    code, _, _ = cli(project, "queue", "sync", env={"FACTORY_FAULT": "kill:.factory/queue/state.json"})
    assert code == -signal.SIGKILL
    assert (index.read_bytes() if index.exists() else None) == before
    path = project / ".factory/tickets/a1/ticket.md"
    assert "> Keep two copies." in path.read_text()
    return path


def test_one_retry_finishes_a_batch_beside_an_earlier_claim(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "old", "Index", "List active files.")
    ok(project, cli, "queue", "sync")
    ok(project, cli, "queue", "claim", "old")
    claim = state(project)["items"]["old"]
    ticket(project, "a1", "Copies", "Keep two copies.")
    ticket(project, "b2", "Archive", "List expired files.")
    first = interrupt(project, cli)
    second = project / ".factory/tickets/b2/ticket.md"
    original = [first.read_bytes(), second.read_bytes()]
    ok(project, cli, "queue", "sync")
    saved = state(project)
    assert saved["items"]["old"] == claim
    for name in ("a1", "b2"):
        entry = saved["items"][name]
        assert entry["imported"] and sum(e["event"] == "imported" for e in entry["history"]) == 1
        assert nxt(project, cli, "--ticket", name)["ticket"] == name
    assert ok(project, cli, "queue", "sync")["items"] == []
    assert state(project) == saved
    assert [first.read_bytes(), second.read_bytes()] == original


def test_an_obsolete_assignment_cannot_start_before_recovery(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Copies", "Keep two copies.")
    path = interrupt(project, cli)
    ticket(project, "a1", "Copies", "Keep four copies.")
    commit_all(project)
    assert nxt(project, cli, "--ticket", "a1")["ticket"] is None
    assert cli(project, "begin", "a1", "--session", "early", "--lane", "fast")[0] == 1
    ok(project, cli, "queue", "sync")
    commit_all(project)
    ok(project, cli, "begin", "a1", "--session", "fresh", "--lane", "fast")
    assert "> Keep four copies." in path.read_text() and "Keep two copies." not in path.read_text()


@pytest.mark.parametrize("origin", ["manual", "identical", "replaced"])
def test_a_local_collision_never_grants_ownership_or_stalls_other_intake(project, cli, origin):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Copies", "Keep two copies.")
    path = project / ".factory/tickets/a1/ticket.md"
    if origin == "replaced":
        interrupt(project, cli)
        temp = path.with_suffix(".new")
        temp.write_bytes(path.read_bytes())
        temp.replace(path)
    else:
        path.parent.mkdir(parents=True)
        if origin == "identical":
            donor = repository(project.parent / "donor", "main")
            ticket(donor, "a1", "Copies", "Keep two copies.")
            ok(donor, cli, "queue", "sync")
            path.write_bytes((donor / path.relative_to(project)).read_bytes())
        else:
            path.write_text("---\nkind: feature\n---\nKeep my original instructions.\n")
    original = path.read_bytes()
    ticket(project, "b2", "Archive", "List expired files.")
    ok(project, cli, "queue", "sync")
    assert [i["id"] for i in ok(project, cli, "queue", "show")["inbox"]] == ["a1"]
    assert not state(project)["items"]["a1"].get("imported")
    assert nxt(project, cli, "--ticket", "b2")["ticket"] == "b2"
    ticket(project, "a1", "Copies", "Keep four copies.")
    ok(project, cli, "queue", "sync")
    assert path.read_bytes() == original
    assert not state(project)["items"]["a1"].get("imported")


def test_a_second_interruption_keeps_the_corrected_assignment(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Copies", "Keep two copies.")
    path = interrupt(project, cli)
    ticket(project, "a1", "Copies", "Keep four copies.")
    commit_all(project)
    alias = project / ".factory/tickets/A1/ticket.md"
    if alias.exists() and alias.samefile(path):
        assert cli(project, "begin", "A1", "--session", "early", "--lane", "fast")[0] == 1
    code, _, _ = cli(project, "queue", "sync", env={"FACTORY_FAULT": "kill:.factory/queue/state.json"})
    assert code == -signal.SIGKILL
    corrected = path.read_bytes()
    assert b"> Keep four copies." in corrected and b"Keep two copies." not in corrected
    ok(project, cli, "queue", "sync")
    assert path.read_bytes() == corrected and state(project)["items"]["a1"]["imported"]
    assert nxt(project, cli, "--ticket", "a1")["ticket"] == "a1"


def test_restoring_an_edited_import_in_place_clears_the_hold(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Copies", "Keep two copies.")
    path = interrupt(project, cli)
    original = path.read_bytes()
    with path.open("ab") as handle:
        handle.write(b"Keep a local backup.\n")
    ok(project, cli, "queue", "sync")
    assert [i["id"] for i in ok(project, cli, "queue", "show")["inbox"]] == ["a1"]
    assert nxt(project, cli, "--ticket", "a1")["ticket"] is None
    path.write_bytes(original)
    ok(project, cli, "queue", "sync")
    assert ok(project, cli, "queue", "show")["inbox_total"] == 0
    assert path.read_bytes() == original and state(project)["items"]["a1"]["imported"]
    assert nxt(project, cli, "--ticket", "a1")["ticket"] == "a1"
