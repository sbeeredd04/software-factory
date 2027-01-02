"""A session can locate a candidate without opening any assignment."""
import json

from conftest import PLUGIN, git
from factory_cli import assignment, focus
from factory_cli.common import Context
from test_assignment import BRIEF, SESSION
from test_queue import ticket
from test_work_status import snapshot


def test_session_inventory_only_adds_focus_and_candidate(cli, project, tmp_path):
    ticket(project, "spare", "Measure orders", "Private order details.")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "queue", "sync")[0] == 0
    assert cli(project, "begin", "held", *SESSION, "--lane", "fast", "--ask", "Private notes")[0] == 0
    assert cli(project, "focus", *SESSION, "--ticket", "held")[0] == 0
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "saved.json").write_text(json.dumps(dict(schema=1, ticket="saved", revision="a"*40, brief=BRIEF)))
    (folder / "bad.json").write_text("invalid")
    plain = cli(project, "assignment")[1]
    assert plain["available"] == ["saved"] and plain["invalid_handoffs"] == ["bad"]
    assert "focus" not in plain and "selection" not in plain
    for label, goal, candidate in (("owner", "held", "held"), ("other", None, "spare")):
        args = ("--session", label)
        work = cli(project, "status", "--work", *args)[1]
        before = snapshot(project)
        code, view, raw = cli(project, "assignment", *args)
        assert code == 0 and snapshot(project) == before
        assert view.pop("focus") == work["focus"] == goal
        assert view.pop("selection") == {"ticket": candidate} == {"ticket": work["selection"]["ticket"]}
        assert "Private" not in raw and BRIEF["objective"] not in raw
        assert view["run"] is None and view["execution"] == "unconfirmed"
        assert "candidate" in view.pop("notice")
        assert view == {k: v for k, v in plain.items() if k != "notice"}
    lane = tmp_path / "lane"
    git(project, "worktree", "add", "-q", "-b", "side", str(lane), "HEAD")
    linked = cli(lane, "assignment", *SESSION)[1]
    assert linked["focus"] == "held" and linked["execution"] == "unconfirmed"
    assert linked["available"] == [] and linked["run"] is None
    assert linked["selection"]["ticket"] == cli(lane, "next", *SESSION)[1]["ticket"]
    assert cli(project, "assignment", "held", *SESSION)[1]["execution"] == "owned"
    assert cli(project, "assignment", "held", "--session", "other")[1]["execution"] == "held_elsewhere"


def test_session_host_scope_and_no_identity(cli, project):
    assert cli(project, "assignment", *SESSION)[1] == cli(project, "assignment")[1]
    ticket(project, "alpha", "Count orders", "Count orders by month.")
    ticket(project, "goal", "Print totals", "Show the total.", "after: [route]\n")
    route = ticket(project, "route", "Compute route", "Find stops.")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "queue", "sync")[0] == 0
    host = {"CLAUDE_CODE_SESSION_ID": "host"}
    assert cli(project, "focus", *SESSION, "--ticket", "alpha")[0] == 0
    assert cli(project, "focus", *SESSION, "--ticket", "goal", env=host)[0] == 0
    plain = cli(project, "assignment")[1]
    assert cli(project, "assignment", env=host)[1] == plain
    assert cli(project, "assignment", "--session", "  ")[1] == plain
    assert cli(project, "assignment", *SESSION, env={"FACTORY_UNATTENDED": "1"})[1] == plain
    view = cli(project, "assignment", *SESSION, env=host)[1]
    assert view["focus"] == "goal" and view["selection"] == {"ticket": "route"}
    route.write_text("Changed request\n")
    assert cli(project, "assignment", *SESSION, env=host)[1]["selection"] == {"ticket": None}


def test_bad_focus_preserves_inventory_without_queue_fallback(cli, project, monkeypatch):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ctx = Context(project=project, plugin_root=PLUGIN)
    assert cli(project, "begin", "held", *SESSION, "--ask", "Private notes")[0] == 0
    assert cli(project, "focus", *SESSION, "--ticket", "held")[0] == 0
    monkeypatch.setattr(focus, "read_json", lambda p: {"schema": 1, "sessions": {"owner": "../bad"}})
    monkeypatch.delattr(assignment.scheduler, "preview")
    result = assignment._view(ctx, None, "owner")
    assert "selection" not in result and "unavailable" in result["notice"]
    assert "../bad" not in json.dumps(result)


def test_unreadable_preview_keeps_the_handoff_list(cli, project, monkeypatch, capsys):
    from factory_cli import runs
    from factory_cli.cli import main

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    folder = project / "sstack-handoffs"
    folder.mkdir()
    (folder / "saved.json").write_text(json.dumps(dict(schema=1, ticket="saved", revision="a"*40, brief=BRIEF)))
    monkeypatch.delenv("FACTORY_UNATTENDED", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    before = snapshot(project)
    capsys.readouterr()
    for malformed in ({}, None, {"ticket": [], "phase": "build"}):
        monkeypatch.setattr(runs, "list_runs", lambda ctx: [malformed])
        code = main(["--project", str(project), "assignment", *SESSION])
        listing = json.loads(capsys.readouterr().out)
        assert code == 0, listing
        assert listing["available"] == ["saved"] and listing["execution"] == "unconfirmed"
        assert "unavailable" in listing["notice"] and "selection" not in listing
    assert snapshot(project) == before
