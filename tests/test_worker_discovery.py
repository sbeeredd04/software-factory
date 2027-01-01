"""A focused host can check the worker on its current branch without taking its claim."""
import shlex
from unittest.mock import patch

from conftest import PLUGIN
from factory_cli import next as scheduler, work_status
from factory_cli.common import Context
from test_next import LATER, commit_all
from test_queue import ticket
from test_work_status import inspect, snapshot


def test_host_can_check_its_focused_worker_without_changing_selection(cli, project, monkeypatch):
    env = {"CLAUDE_CODE_SESSION_ID": "desk"}
    host = ("--session", "desk")
    worker = ("--session", "route-team")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "trip", "Print totals", "Show the total.", "after: [route, fares]\n")
    route = ticket(project, "route", "Compute route", "Find stops.")
    ticket(project, "fares", "Calculate fares", "Find prices.")
    assert cli(project, "queue", "sync")[0] == 0
    commit_all(project)
    assert cli(project, "focus", "--ticket", "trip", *host, env=env)[0] == 0
    for second, (name, label) in enumerate((("route", worker), ("fares", host), ("route", worker)), 1):
        code, data, _ = cli(project, "begin", name, *label, "--lane", "fast",
                            env=env | {"FACTORY_NOW": f"2026-01-01T00:00:0{second}Z"})
        assert code == 0, data
        if name == "fares":  # The older worker is eligible, but its branch is elsewhere.
            assert "sstack assignment" not in inspect(cli, project, *host, env=env)["action"]
    before = snapshot(project)
    view = inspect(cli, project, *host, env=env)
    assert view["selection"]["ticket"] == "fares"
    row = next(r for r in view["runs"] if r["ticket"] == "route")
    assert row["branch"] == view["branch"] and row["claim"] == "held_elsewhere"
    assert "sstack assignment route --session route-team" in view["action"]
    assert cli(project, "assignment", "route", *worker, env=env)[1]["execution"] == "owned"
    explicit = inspect(cli, project, *worker, env=env)
    assert explicit["selection"]["ticket"] == "route" and "sstack assignment" not in explicit["action"]
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", host[-1])
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:04Z")
    with patch.object(scheduler, "_scan", wraps=scheduler._scan) as scan:
        assert work_status.inspect(Context(project, PLUGIN), None, host[-1]) == view
        assert scan.call_count == 1
    assert snapshot(project) == before

    route.write_text("Changed request\n")
    assert "sstack assignment" not in inspect(cli, project, *host, env=env)["action"]


def test_host_can_check_a_focused_worker_even_when_no_ticket_was_selected(cli, project):
    env = {"CLAUDE_CODE_SESSION_ID": "desk"}
    label = "-night shift's $(date)"
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "trip", f"--session={label}", "--ask", "Find stops.", "--lane", "fast", env=env)[0] == 0
    assert cli(project, "focus", "--ticket", "trip", env=env)[0] == 0
    view = inspect(cli, project, "--session", "desk", env=env)
    assert view["selection"]["ticket"] is None and view["runs"][0]["claim"] == "held_elsewhere"
    assert "sstack assignment trip" in view["action"]
    command = shlex.split(view["action"].split("sstack ")[-1])
    assert command == ["assignment", "trip", f"--session={label}"]
    assert cli(project, *command, env=env)[1]["execution"] == "owned"


def test_only_the_focused_host_gets_a_hint_for_eligible_live_work(cli, project):
    env = {"CLAUDE_CODE_SESSION_ID": "desk"}
    host = ("--session", "desk")
    worker = ("--session", "route-team")
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    assert cli(project, "begin", "trip", *worker, "--ask", "Find stops.", "--lane", "fast", env=env)[0] == 0
    assert "sstack assignment" not in inspect(cli, project, *host, "--ticket", "trip", env=env)["action"]
    foreign = {"CLAUDE_CODE_SESSION_ID": "other"}
    for identity in (env, foreign):
        assert cli(project, "focus", "--ticket", "trip", env=identity)[0] == 0
    for session, identity in [(host, {}), (host, env | LATER), ((), env), (("--session", "other"), foreign),
                              (("--session", "unrelated"), env)]:
        assert "sstack assignment" not in inspect(cli, project, *session, env=identity)["action"]
    assert cli(project, "run", "job", "trip", *worker, "--job", "audit", "--state", "started", env=env)[0] == 0
    assert "sstack assignment" not in inspect(cli, project, *host, env=env)["action"]
    assert cli(project, "run", "job", "trip", *worker, "--job", "audit", "--state", "finished",
               "--exit-code", "0", env=env)[0] == 0
    assert cli(project, "run", "advance", "trip", "parked", *worker, "--question", "Which stop?", env=env)[0] == 0
    assert "sstack assignment" not in inspect(cli, project, *host, env=env)["action"]
