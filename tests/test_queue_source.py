"""A named missing request can be traced to an unchanged local source without reviving it."""

import json

from conftest import git
from test_queue_revision import ok
from test_work_status import snapshot


def interrupted(cli, project):
    ok(project, cli, "setup", "--portable", "--commit")
    overrides = project / ".factory/overrides.toml"
    overrides.write_text(overrides.read_text() + '\n[queue]\ndir = "incoming requests"\n')
    git(project, "commit", "-qam", "Use the project inbox")
    git(project, "switch", "-qc", "earlier-shift")
    source = project / "incoming requests/print file.md"
    source.parent.mkdir()
    source.write_text("---\nid: flyers\ntitle: Flyers\nstatus: open\n---\nPrivate count.\n")
    source.with_name("unrelated.md").write_text("---\nid: fare\ntitle: Fare\n---\nPrivate prices.\n")
    git(project, "add", "incoming requests")
    git(project, "commit", "-qm", "Queue the requests")
    tip = git(project, "rev-parse", "HEAD")
    ok(project, cli, "queue", "sync")
    git(project, "switch", "-q", "main")
    git(project, "tag", "earlier-shift")
    return source, tip


def test_missing_request_reports_only_an_exact_local_source_on_named_inspection(cli, project):
    source, tip = interrupted(cli, project)
    before = snapshot(project)
    named = ok(project, cli, "queue", "show", "--ticket", "flyers")
    item = named["items"]["flyers"]
    assert "withdrawn" in item["refresh"] and "source missing" in item["refresh"]
    assert item["source_match"] == {"path": "incoming requests/print file.md", "branch": "earlier-shift", "commit": tip}
    assert all(text not in json.dumps(named) for text in ("Private", "fare", "unrelated.md", "git restore", str(project)))
    broad = ok(project, cli, "queue", "show")
    assert "queue show --ticket" not in str(ok(project, cli, "next"))
    choice = ok(project, cli, "next", "--ticket", "flyers")
    assert choice["ticket"] is None and "queue show --ticket flyers" in choice["reason"]
    assert all(text not in str([broad, choice]) for text in ("earlier-shift", "print file.md", "unrelated.md", tip))
    assert snapshot(project) == before and not source.exists()
    assert cli(project, "begin", "flyers", "--session", "later")[1]["error"]["code"] == "queue_hold"


def test_moved_branch_and_changed_working_source_do_not_get_old_advice(cli, project):
    source, _ = interrupted(cli, project)
    git(project, "switch", "-q", "earlier-shift")
    source.write_text(source.read_text() + "Private correction.\n")
    item = ok(project, cli, "queue", "show", "--ticket", "flyers")["items"]["flyers"]
    assert "queue pull" in item["refresh"] and "source_match" not in item
    git(project, "commit", "-qam", "Change the source")
    git(project, "switch", "-q", "main")
    item = ok(project, cli, "queue", "show", "--ticket", "flyers")["items"]["flyers"]
    assert "withdrawn" in item["refresh"] and "source_match" not in item
    assert "earlier-shift" not in str(item) and "Private correction" not in str(item)


def test_a_withdrawn_source_is_not_a_match_even_when_the_queue_cursor_ignores_status(cli, project):
    source, _ = interrupted(cli, project)
    git(project, "switch", "-q", "earlier-shift")
    source.write_text(source.read_text().replace("status: open", "status: withdrawn"))
    git(project, "commit", "-qam", "Withdraw the request")
    git(project, "switch", "-q", "main")
    item = ok(project, cli, "queue", "show", "--ticket", "flyers")["items"]["flyers"]
    assert "source_match" not in item and "earlier-shift" not in str(item)


def test_sync_locates_only_unchanged_open_imports_without_reimporting(cli, project):
    from test_queue import state, ticket

    ok(project, cli, "setup", "--portable", "--commit")
    git(project, "switch", "-qc", "morning")
    ticket(project, "counts", "Flyers", "Count flyers.", "id: flyers\n")
    closed = ticket(project, "route", "Route", "Print directions.")
    ticket(project, "bins", "Bins", "Number each bin.")
    ticket(project, "decision", "Budget", "Pick a price.", "labels: [decision]\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "File requests")
    tip = git(project, "rev-parse", "HEAD")
    # A detached import, like an earlier release, has digests but no location.
    git(project, "switch", "-q", "--detach")
    ok(project, cli, "queue", "sync")
    before = state(project)
    assert not before.get("origins")
    git(project, "switch", "-q", "morning")
    closed.write_text(closed.read_text().replace("status: open", "status: withdrawn"))
    draft = project / ".factory/tickets/bins/ticket.md"
    draft.write_text(draft.read_text() + "Private local edit.\n")
    saved = draft.read_bytes()
    empty = {"items": [], "source": "local"}
    assert ok(project, cli, "queue", "pull") == empty and state(project) == before
    assert ok(project, cli, "queue", "sync") == empty
    after = state(project)
    assert set(after["origins"]) == {"flyers"}
    assert after == {**before, "origins": after["origins"]} and draft.read_bytes() == saved

    # A later sync on another branch must not repoint the original import.
    git(project, "switch", "-qc", "evening")
    assert ok(project, cli, "queue", "sync") == empty and state(project) == after
    git(project, "restore", "--", "backlog/route.md")
    git(project, "switch", "-q", "main")
    item = ok(project, cli, "queue", "show", "--ticket", "flyers")["items"]["flyers"]
    assert item["source_match"] == {"branch": "morning", "commit": tip, "path": "backlog/counts.md"}
    assert "withdrawn" in item["refresh"] and not (project / "backlog/counts.md").exists()
