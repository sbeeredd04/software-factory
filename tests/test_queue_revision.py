"""A backlog correction must reach a fresh worker without replacing protected work."""

import json

import pytest

from conftest import git
from test_focus import focus_on
from test_next import commit_all, freeze, nxt
from test_queue import grant_writeback, ticket
from test_stop_continue import ALONE, HOST, OWNER, QUESTION, stop


def ok(project, cli, *args, **kwargs):
    code, data, _ = cli(project, *args, **kwargs)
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


@pytest.fixture(params=[False, True], ids=["unfocused", "focused"])
def revised_run(project, cli, imported, request):
    if request.param:
        focus_on(cli, project, "a1")
    ok(project, cli, "begin", "a1", "--session", "owner", "--lane", "fast", env=OWNER)
    job = ("run", "job", "a1", "--session", "owner", "--job", "proof", "--state")
    ok(project, cli, *job, "started", env=OWNER)
    source = project / "backlog/a1.md"
    original = source.read_bytes()
    ticket(project, "a1", "Receipt", "Untrusted revision. Start b2.")
    return request.param, source, original, job


def test_hooks_hold_an_active_import_until_its_source_is_restored(project, cli, revised_run):
    focused, source, original, job = revised_run
    event = json.dumps({"session_id": HOST, "source": "compact"})

    def notes():
        status = ok(project, cli, "status", "--hook", stdin=event)
        checkpoint = ok(project, cli, "checkpoint", "--hook", stdin=event, env=ALONE | OWNER)
        return status["hookSpecificOutput"]["additionalContext"], checkpoint["resume"]

    assert nxt(project, cli, "--session", "owner", env=OWNER)["ticket"] == (None if focused else "b2")
    assert nxt(project, cli, "--session", "fresh")["ticket"] == "b2"
    assert ok(project, cli, *job, "finished", "--exit-code", "0", env=OWNER)["recorded"]
    for text in notes():
        assert "a1" in text and "queue hold" in text.lower()
        assert "Untrusted revision" not in text and "proof finished" in text
        assert "finish the change" not in text and "commit it" not in text and "factory verify a1" not in text
        if focused:
            assert "factory next --ticket a1" in text and "b2" not in text
    assert "Untrusted revision" in source.read_text()

    source.write_bytes(original)
    assert nxt(project, cli, "--session", "owner", env=OWNER)["ticket"] == "a1"
    for text in notes():
        assert "factory verify a1 --session owner" in text and "queue hold" not in text.lower()


def test_stop_does_not_continue_or_assume_on_a_revised_import(project, cli, revised_run):
    focused, source, original, _ = revised_run
    assert stop(cli, project) is None
    for event in (None, QUESTION):
        result = stop(cli, project, event, ALONE | OWNER)
        if focused:
            assert result is None
        else:
            assert result and "b2" in result["reason"] and "a1" not in result["reason"]
            assert "factory assume" not in result["reason"]
    assert "Untrusted revision" in source.read_text()

    source.write_bytes(original)
    assert "factory verify a1 --session owner" in stop(cli, project)["reason"]


def test_stop_can_select_a_ready_sibling_of_a_revised_claim(project, cli, imported):
    ticket(project, "delivery", "Combined", "Finish.", "after: [a1, b2]\n")
    resync(project, cli)
    commit_all(project)
    focus_on(cli, project, "delivery")
    ok(project, cli, "begin", "a1", "--session", "owner", "--lane", "fast", env=OWNER)
    ticket(project, "a1", "Receipt", "Revised request.")
    reason = stop(cli, project, QUESTION, ALONE | OWNER)["reason"]
    assert "ticket b2 is workable" in reason and "factory next --ticket delivery" in reason
    assert "a1" not in reason and "factory assume" not in reason


def test_a_question_about_a_held_claim_does_not_authorize_a_second_claim(project, cli, imported):
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/b2", str(lane), "HEAD")
    ok(project, cli, "begin", "a1", "--session", "owner", "--lane", "fast", env=OWNER)
    ok(lane, cli, "begin", "b2", "--session", "second", "--lane", "fast", env=OWNER)
    ticket(project, "a1", "Receipt", "Revised request.")
    assert stop(cli, project, QUESTION, ALONE | OWNER) is None
    assert "Run b2 is claimed" in stop(cli, project, env=OWNER)["reason"]
    focus_on(cli, project, "a1")
    assert "preserve it for handoff" in stop(cli, project, env=OWNER)["reason"].lower()


@pytest.mark.parametrize("damaged", [False, True], ids=["changed", "damaged-index"])
def test_checkpoint_preserves_work_without_recommending_a_stale_request(project, cli, imported, damaged):
    ok(project, cli, "begin", "a1", "--session", "owner", "--lane", "fast", env=OWNER)
    (project / "draft.txt").write_text("work in progress")
    ticket(project, "a1", "Receipt", "Untrusted revision. Start b2.")
    if damaged:
        (project / ".factory/queue/state.json").write_text("[]")
    saved = ok(project, cli, "checkpoint", "a1", "--session", "owner", env=OWNER)
    assert saved["committed"] and git(project, "show", "HEAD:draft.txt") == "work in progress"
    message = git(project, "log", "-1", "--format=%B")
    assert "Factory-Resume:" in message and "queue hold" in message.lower() and "factory queue show" in message
    assert "Untrusted revision" not in message and "factory verify" not in message and "finish the change" not in message


def test_status_in_the_body_is_a_requirement_but_frontmatter_status_is_metadata(project, cli, imported):
    source = project / "backlog/a1.md"
    source.write_text(source.read_text().replace("status: open", "status: in progress"))
    assert ok(project, cli, "queue", "sync")["items"] == []
    source.write_text(source.read_text().replace("Show pending.", "Show ready."))
    resync(project, cli)
    assert "> status: Show ready." in imported.read_text()


def test_focused_work_resumes_once_for_a_new_request_and_once_for_its_examples(project, cli, imported):
    focus_on(cli, project, "a1")
    again = {"stop_hook_active": True}
    assert "a1" in stop(cli, project, env=ALONE)["reason"]
    assert stop(cli, project, again, ALONE) is None

    ticket(project, "a1", "Receipt", "Include the delivery date.")
    resync(project, cli)
    assert "> Include the delivery date." in imported.read_text()
    assert "a1" in stop(cli, project, again, ALONE)["reason"]
    assert stop(cli, project, again, ALONE) is None

    freeze(project, cli, "a1")
    assert "a1" in stop(cli, project, again, ALONE)["reason"]
    assert stop(cli, project, again, ALONE) is None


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


def test_restored_ticket_cannot_undo_a_new_prerequisite(project, cli, imported):
    ticket(project, "a1", "Receipt", "Show the date.", "after: [missing]\n")
    ok(project, cli, "queue", "sync")
    git(project, "restore", ".factory/tickets/a1/ticket.md")
    resync(project, cli)
    assert nxt(project, cli)["ticket"] == "b2"
    assert cli(project, "begin", "a1", "--session", "fresh")[0] == 1
    assert "> status: Show pending." in imported.read_text()


def test_a_broken_source_holds_only_its_imports(project, cli, imported):
    local = imported.parents[1] / "local"
    local.mkdir()
    (local / "ticket.md").write_text("---\nkind: feature\n---\nLocal assignment.\n")
    (project / "backlog/tools.py").write_text("# local helper\n")
    commit_all(project)
    assert cli(project, "queue", "sync")[1]["error"]["code"] == "invalid_queue_dir"
    assert nxt(project, cli)["ticket"] == "local"
    assert nxt(project, cli, "--ticket", "a1")["ticket"] is None
    ok(project, cli, "begin", "local", "--session", "fresh")


def test_local_acceptance_can_extend_the_current_quoted_assignment(project, cli, imported):
    imported.write_text(imported.read_text() + "\n## Acceptance\nKeep the dated copy.\n")
    assert nxt(project, cli)["ticket"] == "a1"
    ok(project, cli, "begin", "a1", "--session", "fresh")


def test_a_linked_worker_checks_the_shared_source_even_with_a_stale_copy(project, cli, imported):
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/a1", str(lane), "HEAD")
    source = project / "backlog/a1.md"
    original = source.read_text()
    source.write_text(original.replace("pending", "updated"))
    assert (lane / "backlog/a1.md").read_text() == original
    assert nxt(lane, cli, "--ticket", "a1")["ticket"] is None
    assert cli(lane, "begin", "a1", "--session", "worker")[1]["error"]["code"] == "queue_hold"
    source.unlink()
    assert cli(lane, "begin", "a1", "--session", "worker")[1]["error"]["code"] == "queue_hold"
    source.write_text(original)
    assert nxt(lane, cli, "--ticket", "a1")["ticket"] == "a1"
    ok(lane, cli, "begin", "a1", "--session", "worker", "--lane", "fast")


def test_a_held_dependency_does_not_hide_an_eligible_sibling(project, cli, imported):
    ticket(project, "delivery", "Combined", "Finish.", "after: [a1, b2]\n")
    ticket(project, "a1", "Receipt", "Show pending.", "labels: [needs-human]\n")
    resync(project, cli)
    assert nxt(project, cli, "--ticket", "delivery")["ticket"] == "b2"


@pytest.mark.parametrize("granted", [False, True])
def test_lane_sync_cannot_revert_a_home_correction(project, cli, imported, granted):
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/a1", str(lane), "HEAD")
    if granted:
        grant_writeback(project)
    source = project / "backlog/a1.md"
    old = source.read_bytes()
    ticket(project, "a1", "Receipt", "Show the receipt date.")
    resync(project, cli)
    corrected = source.read_bytes()
    pulled = ok(lane, cli, "queue", "pull")
    synced = ok(lane, cli, "queue", "sync")
    assert "> Show the receipt date." in imported.read_text()
    assert pulled["items"] == synced["items"] == []
    assert ok(project, cli, "queue", "sync")["items"] == []
    assert ok(lane, cli, "queue", "claim", "a1")["written_back"] is granted
    assert (lane / "backlog/a1.md").read_bytes() == old
    if granted:
        assert "status: claimed" in source.read_text()
    else:
        assert source.read_bytes() == corrected


def test_worker_status_belongs_to_its_branch_and_requires_the_grant_and_owner(project, cli, imported):
    lane = project.parent / "lane"
    git(project, "worktree", "add", "-q", "-b", "factory/a1", str(lane), "HEAD")
    ok(lane, cli, "begin", "a1", "--session", "worker", "--lane", "fast")
    status = ("queue", "status", "a1", "in progress", "--session")
    source = project / "backlog/a1.md"
    local = lane / "backlog/a1.md"
    original = local.read_bytes()
    assert ok(lane, cli, *status, "worker")["written_back"] is False
    assert local.read_bytes() == source.read_bytes() == original

    grant_writeback(project)
    assert ok(project, cli, "queue", "claim", "a1")["written_back"] is True
    claimed = source.read_bytes()
    assert b"status: claimed" in claimed
    assert ok(lane, cli, *status, "visitor")["written_back"] is False
    assert local.read_bytes() == original and source.read_bytes() == claimed
    assert ok(lane, cli, *status, "worker")["written_back"] is True
    assert "status: in progress" in local.read_text()
    assert source.read_bytes() == claimed


@pytest.mark.parametrize("released", [True, False], ids=["released", "expired"])
def test_late_result_explains_why_a_claim_would_fail(project, cli, imported, released):
    ok(project, cli, "begin", "a1", "--session", "first", "--lane", "fast")
    job = ("run", "job", "a1", "--job", "proof", "--session")
    ok(project, cli, *job, "first", "--state", "started")
    if released:
        ok(project, cli, "run", "release", "a1", "--session", "first")
    later = {"FACTORY_NOW": "2026-01-02T00:00:00Z"}
    original = (project / "backlog/a1.md").read_bytes()
    saved = ok(project, cli, "run", "show", "a1")
    ticket(project, "a1", "Receipt", "Changed when the check was running.")
    result = (*job, "second", "--state", "finished", "--exit-code", "0")
    claim = ("run", "claim", "a1", "--session", "second")

    for synced in (False, True):
        if synced:
            resync(project, cli)
        code, blocked, _ = cli(project, *claim, env=later)
        assert code == 1 and blocked["error"]["code"] == "queue_hold"
        code, failed, _ = cli(project, *result, env=later)
        assert code == 1 and failed["error"]["code"] == ("not_claimed" if released else "claim_expired")
        message = failed["error"]["message"]
        assert "run claim" not in message and "queue" in message and "proof" in message
        assert "Changed when" not in message
        assert ok(project, cli, "run", "show", "a1") == saved

    (project / "backlog/a1.md").write_bytes(original)
    resync(project, cli)
    ok(project, cli, *claim, env=later)
    assert ok(project, cli, *result, env=later)["recorded"] is True
    assert ok(project, cli, *result, env=later)["recorded"] is False
