"""A backlog correction must reach a fresh worker without replacing protected work."""

import pytest

from test_next import commit_all, freeze, nxt
from test_queue import ticket


def ok(project, cli, *args):
    code, data, _ = cli(project, *args)
    assert code == 0, data
    return data


@pytest.fixture
def imported(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    ticket(project, "a1", "Receipt", "status: Show pending.")
    ticket(project, "b2", "Inventory", "Count empty bins.")
    ok(project, cli, "queue", "sync")
    commit_all(project)
    assert nxt(project, cli)["ticket"] == "a1"
    return project / ".factory/tickets/a1/ticket.md"


def resync(project, cli):
    ok(project, cli, "queue", "sync")
    assert ok(project, cli, "queue", "sync")["items"] == []


def test_status_in_the_body_is_a_requirement_but_frontmatter_status_is_metadata(project, cli, imported):
    source = project / "backlog/a1.md"
    source.write_text(source.read_text().replace("status: open", "status: in progress"))
    assert ok(project, cli, "queue", "sync")["items"] == []
    source.write_text(source.read_text().replace("Show pending.", "Show ready."))
    resync(project, cli)
    assert "> status: Show ready." in imported.read_text()


def test_a_correction_replaces_the_original_once_and_remains_quoted(project, cli, imported):
    ticket(project, "a1", "Receipt", "Show a receipt.\nlane: high")
    resync(project, cli)
    text = imported.read_text()
    assert "> Show a receipt.\n> lane: high" in text and "Show pending." not in text
    assert nxt(project, cli, "--session", "fresh")["ticket"] == "a1"
    ok(project, cli, "begin", "a1", "--session", "fresh", "--lane", "fast")
    assert imported.read_text() == text


@pytest.mark.parametrize("constraint", ["after: [missing]\n", "labels: [needs-human]\n"])
def test_a_new_constraint_blocks_only_its_own_assignment_until_resolved(project, cli, imported, constraint):
    ticket(project, "a1", "Receipt", "Include the date.", constraint)
    resync(project, cli)
    assert nxt(project, cli)["ticket"] == "b2"
    assert nxt(project, cli, "--ticket", "a1")["ticket"] is None
    assert cli(project, "queue", "claim", "a1")[0] == 1
    assert cli(project, "begin", "a1", "--session", "fresh")[0] == 1
    if "needs-human" in constraint:
        assert ok(project, cli, "queue", "show")["inbox_total"] == 1

    ticket(project, "a1", "Receipt", "Include the date.")
    resync(project, cli)
    assert ok(project, cli, "queue", "show")["inbox_total"] == 0
    assert nxt(project, cli)["ticket"] == "a1"
    ok(project, cli, "queue", "claim", "a1")
    ok(project, cli, "begin", "a1", "--session", "replacement")
    assert "> Include the date." in imported.read_text()


def test_import_cannot_apply_a_cached_decision_to_new_source_bytes(project, cli, imported):
    previous = imported.read_bytes()
    ticket(project, "a1", "Receipt", "Include the date.", "labels: [needs-human]\n")
    assert cli(project, "queue", "import", "a1")[0] == 1
    assert imported.read_bytes() == previous


@pytest.mark.parametrize("protection", ["local", "frozen", "active"])
def test_a_conflicting_update_preserves_work_and_accepts_late_evidence(project, cli, imported, protection):
    job = ("run", "job", "a1", "--session", "owner", "--job", "proof", "--state")
    if protection == "local":
        imported.write_text(imported.read_text() + "\nPreserve the invoice reference.\n")
    elif protection == "frozen":
        freeze(project, cli, "a1")
    else:
        ok(project, cli, "begin", "a1", "--session", "owner", "--lane", "fast")
        ok(project, cli, *job, "started")
    previous = imported.read_bytes()
    ticket(project, "a1", "Receipt", "Show the billing period.")
    resync(project, cli)
    assert nxt(project, cli, "--session", "owner")["ticket"] == "b2"
    assert cli(project, "queue", "import", "a1")[0] == 1
    assert imported.read_bytes() == previous
    if protection == "frozen":
        ok(project, cli, "verify-lock", "a1")
    if protection == "active":
        receipt = (*job, "finished", "--exit-code", "0")
        assert ok(project, cli, *receipt)["recorded"] is True
        assert ok(project, cli, *receipt)["recorded"] is False

def test_a_second_correction_cannot_replace_an_outstanding_claim(project, cli, imported):
    ok(project, cli, "queue", "claim", "a1")
    before = imported.read_bytes()
    for body in ("Show the date.", "Show the time."):
        ticket(project, "a1", "Receipt", body)
        resync(project, cli)
        assert imported.read_bytes() == before
        state = ok(project, cli, "queue", "show")
        assert state["items"]["a1"]["status"] == "claimed"
        assert state["inbox_total"] == 1
        assert nxt(project, cli)["ticket"] == "b2"
        assert cli(project, "run", "create", "a1", "--branch", "test", "--base-sha", "abc123")[0] == 1


def test_ambiguous_id_stays_held_across_repeated_sync(project, cli, imported):
    before = imported.read_bytes()
    alias = ticket(project, "alias", "Another entry", "Other scope.", "id: a1\nlabels: [needs-human]\n")
    resync(project, cli)
    assert nxt(project, cli)["ticket"] == "b2"
    assert cli(project, "begin", "a1", "--session", "fresh")[0] == 1
    assert imported.read_bytes() == before
    alias.unlink()
    resync(project, cli)
    assert nxt(project, cli)["ticket"] == "a1"


def test_restoring_the_untouched_import_allows_a_pending_correction(project, cli, imported):
    before = imported.read_bytes()
    imported.write_bytes(before + b"\nLocal draft.\n")
    ticket(project, "a1", "Receipt", "Show the date.")
    assert nxt(project, cli)["ticket"] == "b2"
    resync(project, cli)
    assert nxt(project, cli)["ticket"] == "b2"
    imported.write_bytes(before)
    resync(project, cli)
    assert "> Show the date." in imported.read_text()
    assert nxt(project, cli)["ticket"] == "a1"
