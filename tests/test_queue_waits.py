"""A focused dependency can need a decision before it has a ticket."""

from unittest.mock import patch

import pytest

from conftest import PLUGIN, git
from factory_cli import next as scheduler, queue, queue_local, work_status
from factory_cli.common import Context, FactoryError
from test_queue import ticket
from test_queue_decisions import sync
from test_queue_revision import ok


def test_follow_a_queued_prerequisite_without_repeating_a_private_question(project, cli):
    for i in range(5):
        ticket(project, f"aa-private-{i}", f"Other {i}", "Private alternatives.", "labels: [decision]\n")
    source = ticket(project, "policy", "Tax category", "Pick weekend treatment.", "id: tax\nlabels: [product-call]\n")
    ticket(project, "receipt", "Receipts", "Print a receipt.", "after: [tax]\n")
    ticket(project, "free", "Hours", "Show opening hours.")
    sync(project, cli)
    assert "tax" not in {row["id"] for row in ok(project, cli, "queue", "show")["inbox"]}
    state = project / ".factory/queue/state.json"
    before = state.read_bytes()

    def check(hint):
        choice = ok(project, cli, "next", "--ticket", "receipt")
        work = ok(project, cli, "status", "--work", "--ticket", "receipt")
        code, result, _ = cli(project, "begin", "receipt", "--session", "editor", "--lane", "high")
        assert code == 1 and result["error"]["code"] == "queue_blocked"
        assert choice["ticket"] is None and choice == work["selection"]
        assert work["missing"] == [] and work["after"] == {"receipt": ["tax"]}
        assert work["action"] == choice["queue_waits"]["tax"]
        assert hint in work["action"] and hint in choice["reason"] and hint in result["error"]["message"]
        assert "begin receipt --session editor --lane high" in result["error"]["message"]
        text = str([work, choice, result])
        assert all(secret not in text for secret in ("weekend", "Tax category", "aa-private-", "Other", "Yes or no"))
        assert ("queue show --ticket tax" in text) == (hint == "queue show --ticket tax")

    check("queue show --ticket tax")
    original = source.read_text()
    source.write_text(original + "Updated policy.\n")
    check("queue pull")
    source.unlink()
    check("withdrawn")
    source.write_text(original)
    ticket(project, "conflict", "Other", "Change the rate.", "id: tax\n")
    check("multiple backlog files")
    assert state.read_bytes() == before and not (project / ".factory/runs/receipt.json").exists()
    assert not git(project, "branch", "--list", "factory/receipt")
    assert ok(project, cli, "next")["ticket"] == "free"


def test_one_lookup_per_command_across_shared_and_distinct_prerequisites(project, cli):
    ticket(project, "tax", "Tax rate", "Pick a rate.", "tier: high\n")
    ticket(project, "zone", "Postal area", "Pick a region.", "tier: high\n")
    ticket(project, "order", "Packing list", "Print the lines.", "after: [zone, tax, missing]\n")
    ticket(project, "batch", "Labels", "Print labels.", "after: [tax, order, ready]\n")
    ticket(project, "ready", "Entrance", "Show opening hours.")
    sync(project, cli)
    ctx = Context(project=project, plugin_root=PLUGIN)
    with patch.object(queue_local.LocalBackend, "items", autospec=True, side_effect=queue_local.LocalBackend.items) as scan:
        view = work_status.inspect(ctx, "batch", "editor")
        assert view["missing"] == ["missing"] and view["selection"]["ticket"] == "ready"
        assert "begin" in view["action"] and scan.call_count == 1
        waits = view["selection"]["queue_waits"]
        assert set(waits) == {"tax", "zone"}
        assert scheduler.pick(ctx, "editor", "batch")["queue_waits"] == waits and scan.call_count == 2
        with pytest.raises(FactoryError, match="missing") as exc:
            queue.require_current(ctx, "order", session="editor")
        assert exc.value.code == "queue_blocked"
        assert scan.call_count == 3
        assert "queue_waits" not in scheduler.pick(ctx, "editor")
        assert scan.call_count == 4


def test_a_formerly_ready_prerequisite_can_now_need_review(project, cli):
    ticket(project, "dock", "Time", "Print opening time.")
    ticket(project, "leaflet", "Map", "Include the time.", "after: [dock]\n")
    sync(project, cli)
    assert ok(project, cli, "next", "--ticket", "leaflet")["ticket"] == "dock"
    ticket(project, "dock", "Time", "Private revision.", "labels: [decision]\n")
    ok(project, cli, "queue", "sync")
    result = ok(project, cli, "status", "--work", "--ticket", "leaflet")
    assert not result["missing"] and not result["selection"]["ticket"]
    assert "queue show --ticket dock" in result["action"]
    assert "Private revision" not in str(result)
    code, data, _ = cli(project, "begin", "leaflet", "--session", "local")
    assert code == 1 and "queue show --ticket dock" in data["error"]["message"]


def test_an_import_that_left_the_checkout_does_not_send_workers_back_to_sync(project, cli):
    source = ticket(project, "stock", "Shelf stock", "Count reserve bins.", "id: total\n")
    ticket(project, "report", "Summary", "Publish the count.", "after: [total]\n")
    sync(project, cli)
    original = source.read_bytes()
    source.unlink()
    assert ok(project, cli, "queue", "sync")["items"] == []
    state = project / ".factory/queue/state.json"
    before = state.read_bytes()
    for key in ("total", "report"):
        choice = ok(project, cli, "next", "--ticket", key)
        work = ok(project, cli, "status", "--work", "--ticket", key)
        code, data, _ = cli(project, "begin", key, "--session", "later")
        assert code == 1 and choice["ticket"] is None
        for hint in (choice["reason"], work["action"], data["error"]["message"]):
            assert "total" in hint and "branch" in hint and "withdrawn" in hint
            assert "queue sync" not in hint and "reserve bins" not in hint
    assert "queue sync" not in ok(project, cli, "next")["reason"]
    source.write_bytes(original + b"New count.\n")
    assert "queue pull" in ok(project, cli, "status", "--work", "--ticket", "total")["action"]
    source.write_bytes(original)
    assert ok(project, cli, "next", "--ticket", "report")["ticket"] == "total"
    assert state.read_bytes() == before


def test_pending_checkouts_share_one_queue_read_but_a_later_selection_sees_revisions(project, cli):
    from test_begin_recovery import restrict

    ticket(project, "card", "Card", "Print the venue.")
    ticket(project, "map", "Map", "Mark the route.")
    ticket(project, "wrap", "Wrapper", "Seal the parcels.")
    ticket(project, "ship", "Delivery", "Deliver them.", "after: [card, map, wrap]\n")
    sync(project, cli)
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Record requests")
    git(project, "branch", "print/layout")
    restrict(project)
    for key in ("card", "map"):
        code, body, _ = cli(project, "begin", key, "--session", "day", "--branch", "print/layout", "--lane", "high")
        assert code == 1 and body["error"]["code"] == "base_config_changed"
    ctx = Context(project, PLUGIN)
    with patch.object(queue, "load_state", wraps=queue.load_state) as reads:
        assert scheduler.pick(ctx, "night")["ticket"] == "wrap"
        assert reads.call_count == 1
        assert work_status.inspect(ctx, "ship", "night")["selection"]["ticket"] == "wrap"
        assert reads.call_count == 2
        assert "--lane high" in scheduler.pick(ctx, "night", "card")["reason"]
        assert reads.call_count == 3

    ticket(project, "card", "Address", "Print directions instead.")
    ok(project, cli, "queue", "sync")
    assert scheduler.pick(ctx, "night", "ship")["ticket"] == "card"
    assert "--lane high" in scheduler.pick(ctx, "night", "map")["reason"]
