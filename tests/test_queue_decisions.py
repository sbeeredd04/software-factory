"""The current question must be reachable even when no ticket has been imported."""
import json

import pytest
from conftest import git
from test_queue import ticket
from test_queue_revision import ok


def sync(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    return ok(project, cli, "queue", "sync")


def answer(project, cli, key):
    return ok(project, cli, "queue", "show", "--ticket", key)


def test_focus_reaches_a_decision_beyond_the_inbox_without_exposing_other_requests(project, cli):
    for i in range(6):
        ticket(project, f"aa{i}", f"Other question {i}", "private alternate", "labels: [decision]\n")
    ticket(project, "extra", "Labels", "Pick the weekend wording.", "id: x7\nlabels: [product-call]\n")
    ticket(project, "free", "Receipts", "Include the date.")
    sync(project, cli)
    queue = project / ".factory/queue/state.json"
    before = queue.read_bytes()
    shown = ok(project, cli, "queue", "show")
    assert len(shown["inbox"]) == 4 and shown["inbox_total"] == 7
    assert all(row["id"] != "x7" for row in shown["inbox"])
    chosen = ok(project, cli, "next", "--ticket", "x7")
    assert chosen["ticket"] is None
    for args in ((), ("--ask", "Start the label")):
        code, result, _ = cli(project, "begin", "x7", "--session", "fresh", *args)
        assert code == 1 and result["error"]["code"] == "queue_hold", result
        assert "queue show --ticket x7" in result["error"]["message"]
    focused = answer(project, cli, "x7")
    assert list(focused["items"]) == ["x7"]
    assert focused["inbox"] == [{"id": "x7", "ask": shown["items"]["x7"]["ask"]}]
    assert focused["inbox_total"] == 1
    private = ok(project, cli, "status", "--work", "--ticket", "x7")
    assert "queue show --ticket x7" in private["action"]
    assert "weekend" not in str(private) and "Yes or no" not in str(private)
    assert "queue show --ticket x7" in chosen["reason"]
    assert "Other question" not in json.dumps([chosen, focused, private])
    assert not (project / ".factory/runs/x7.json").exists()
    assert not git(project, "branch", "--list", "factory/x7")
    assert queue.read_bytes() == before
    assert ok(project, cli, "next")["ticket"] == "free"


@pytest.mark.parametrize("mutation", ["correct", "withdraw", "ambiguous", "imported"])
def test_only_a_current_decision_can_prompt_the_director(project, cli, mutation):
    source = ticket(project, "c2", "Check labels", "Choose weekday wording.", "" if mutation == "imported" else "tier: high\n")
    sync(project, cli)
    if mutation == "imported":
        ticket(project, "c2", "Check labels", "Choose weekend wording.", "tier: high\n")
        ok(project, cli, "queue", "sync")
    earlier = ok(project, cli, "queue", "show")["inbox"][0]["ask"]
    if mutation == "withdraw":
        source.unlink()
    elif mutation == "ambiguous":
        ticket(project, "other", "New label", "Show the number.", "id: c2\n")
    else:
        ticket(project, "c2", "Check labels", "Show weekdays first.")
    chosen = ok(project, cli, "next", "--ticket", "c2")
    assert chosen["ticket"] is None and "unknown" not in chosen["reason"]
    assert ok(project, cli, "queue", "show")["inbox"] == []
    detail = answer(project, cli, "c2")
    assert detail["inbox"] == [] and earlier not in str(detail)
    if mutation == "withdraw":
        assert "missing" in chosen["reason"]
    elif mutation == "ambiguous":
        assert "multiple" in chosen["reason"]
    else:
        assert "queue sync" in chosen["reason"]
        ok(project, cli, "queue", "sync")
        assert ok(project, cli, "next", "--ticket", "c2")["ticket"] == "c2"
    assert "unknown ticket" in ok(project, cli, "next", "--ticket", "unrelated")["reason"]


def test_duplicate_and_out_of_scope_do_not_request_another_sync(project, cli):
    git(project, "branch", "fix/t1")
    ticket(project, "t1", "Dates", "Show dates on labels.")
    ticket(project, "t2", "Pricing", "Change the fee.", "repo: unrelated\n")
    sync(project, cli)
    for name, note in (("t1", "duplicate"), ("t2", "out of scope")):
        reason = ok(project, cli, "next", "--ticket", name)["reason"]
        assert note in reason and "queue sync" not in reason
        assert answer(project, cli, name)["inbox"] == []



def test_a_blank_focus_never_broadens_a_private_query(project, cli):
    ticket(project, "none", "Private occurrence", "Owner names", "tier: high\n")
    sync(project, cli)
    code, result, _ = cli(project, "queue", "show", "--ticket", "")
    assert code == 1 and result["error"]["code"] == "invalid_ticket"
    assert "Private occurrence" not in str(result)


def test_a_changed_duplicate_is_historical_in_the_focused_view(project, cli):
    git(project, "branch", "fix/tt4")
    source = ticket(project, "tt4", "Dates", "Keep date formatting.")
    sync(project, cli)
    source.unlink()
    assert "missing" in answer(project, cli, "tt4")["items"]["tt4"]["refresh"]


def test_a_later_duplicate_cannot_take_over_an_active_local_ticket(project, cli):
    ok(project, cli, "setup", "--portable", "--commit")
    args = ("begin", "k4", "--session", "owner")
    ok(project, cli, *args, "--ask", "Fix the units.")
    ticket(project, "k4", "Second request", "A different request")
    assert ok(project, cli, "queue", "sync")["items"][0]["class"] == "duplicate"
    assert ok(project, cli, "next", "--ticket", "k4", "--session", "owner")["ticket"] == "k4"
    assert not ok(project, cli, *args)["created_run"]


def test_a_one_time_review_request_survives_the_recommended_retry(project, cli):
    ticket(project, "c2", "Menu", "Update the menu.", "after: [recipe]\n")
    sync(project, cli)
    code, result, _ = cli(project, "begin", "c2", "--session", "editor", "--lane", "high")
    assert code == 1 and result["error"]["code"] == "queue_blocked"
    assert "begin c2 --session editor --lane high" in result["error"]["message"]
    assert "not saved" in result["error"]["message"]
    assert not (project / ".factory/runs/c2.json").exists()


def test_unavailable_queue_does_not_report_a_withdrawal(project, cli):
    ticket(project, "label", "Hours", "Show opening hours.", "tier: high\n")
    sync(project, cli)
    (project / "backlog/program.py").write_text("print(1)\n")
    held = answer(project, cli, "label")
    assert not held["inbox"]
    assert "Repair" in held["items"]["label"]["refresh"]
    assert "Repair" in ok(project, cli, "next", "--ticket", "label")["reason"]


@pytest.mark.parametrize("clue", ["duplicate", "history"])
def test_check_the_existing_change_before_rebuilding(tmp_path, cli, clue):
    from test_first_run import repository

    sender = repository(tmp_path / "sender", "main")
    source = ticket(sender, "batch", "Orders", "Show the order total.")
    sync(sender, cli)
    git(sender, "add", str(source))
    if clue == "duplicate":
        git(sender, "add", "-f", ".factory/tickets/batch/ticket.md")
    git(sender, "commit", "-qm", "Record batch request")
    local = tmp_path / "worker"
    git(tmp_path, "clone", "--no-local", "-q", str(sender), str(local))
    git(local, "remote", "remove", "origin")
    if clue == "duplicate":
        git(local, "branch", "fix/batch-private")
    ok(local, cli, "setup", "--portable")
    verdict = ok(local, cli, "queue", "sync")["items"][0]
    if clue == "duplicate":
        assert verdict["class"] == "duplicate"
    else:
        assert verdict["outcome"] == "verify-existing"

    for flags in [(), ("--ticket", "batch")]:
        choice = ok(local, cli, "next", *flags)
        assert choice["ticket"] == "batch" and choice["verify_existing"]
        assert clue in choice["reason"]
        assert "batch-private" not in str(choice)
        assert ok(local, cli, "status", "--work", *flags)["action"] == choice["reason"]
    assert not (local / ".factory/runs/batch.json").exists()
    started = ok(local, cli, "begin", "batch", "--session", "owner")
    assert started["created_run"] and started["verify_existing"] and started["reason"] == choice["reason"]
    assert "verify_existing" not in ok(local, cli, "next", "--session", "owner")
    assert "verify_existing" not in ok(local, cli, "begin", "batch", "--session", "owner")
