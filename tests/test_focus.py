"""A bounded assignment survives Stop, compaction and a re-wake without claiming other work."""

import json

import pytest

from test_next import _imported, nxt
from test_stop_continue import ALONE, HOST, OWNER, QUESTION, stop
from test_ticket_meta import set_phase


def fixture(project):
    _imported(project, "a-older")
    _imported(project, "goal", after="prepare")
    _imported(project, "prepare")


def focus_on(cli, project, ticket="goal"):
    code, data, _ = cli(project, "focus", "--ticket", ticket, "--session", "alias", env=OWNER)
    assert code == 0 and data["ticket"] == ticket, data


def test_one_read_does_not_pin_but_focus_survives_a_resume_and_can_be_cleared(cli, project):
    fixture(project)
    assert nxt(project, cli, "--ticket", "goal", env=OWNER)["ticket"] == "prepare"
    assert nxt(project, cli, env=OWNER)["ticket"] == "a-older"
    focus_on(cli, project)
    assert nxt(project, cli, "--session", "alias", env=OWNER)["ticket"] == "prepare"
    assert nxt(project, cli, "--session", "alias")["ticket"] == "a-older"
    assert cli(project, "focus", env=OWNER)[1]["ticket"] == "goal"
    for source in ("compact", "resume"):
        event = json.dumps({"source": source, "session_id": HOST})
        result = cli(project, "status", "--hook", stdin=event)[1]
        assert "factory next --ticket goal" in result["hookSpecificOutput"]["additionalContext"]
    assert "factory next --ticket goal" in cli(project, "checkpoint", "--hook", stdin=event)[1]["resume"]
    assert "prepare" in stop(cli, project, env=ALONE)["reason"]
    set_phase(project, "prepare", "done")
    assert nxt(project, cli, env=OWNER)["ticket"] == "goal"
    set_phase(project, "goal", "done")
    assert nxt(project, cli, env=OWNER)["ticket"] is None
    assert stop(cli, project, env=ALONE) is None
    assert cli(project, "focus", "--clear", env=OWNER)[0] == 0
    assert nxt(project, cli, env=OWNER)["ticket"] == "a-older"


@pytest.mark.parametrize("phase", ["done", "closed", "parked"])
def test_idle_goal_never_restarts_on_a_question_or_an_unrelated_queue(cli, project, phase):
    fixture(project)
    focus_on(cli, project)
    set_phase(project, "goal", phase)
    assert stop(cli, project, QUESTION, ALONE) is None
    assert stop(cli, project, env=ALONE) is None
    assert "a-older" in stop(cli, project, host="other", env=ALONE)["reason"]
    event = {"background_tasks": [{"id": "collect-job"}]}
    assert "collect-job" in stop(cli, project, event, ALONE)["reason"]


def test_focus_errors_never_replace_a_goal_or_fall_through_to_the_backlog(cli, project):
    fixture(project)
    assert cli(project, "focus", "--ticket", "goal")[0] == 1
    assert cli(project, "focus", "--ticket", "goal", "--session", "manual")[0] == 0
    for bad in ("../x", "unknown"):
        assert cli(project, "focus", "--ticket", bad, "--session", "manual")[0] == 1
    assert cli(project, "next", "--session", "manual", "--ticket", "a-older")[0] == 1
    assert nxt(project, cli, "--session", "manual")["ticket"] == "prepare"
    (project / ".factory/tickets/goal/ticket.md").unlink()
    assert nxt(project, cli, "--session", "manual")["ticket"] is None
    assert cli(project, "focus", "--ticket", "a-older", "--session", "manual")[0] == 0
    assert nxt(project, cli, "--session", "manual")["ticket"] == "a-older"


def test_wake_preserves_the_goal_and_stops_when_finished(cli, project, monkeypatch):
    """Intercept the launch itself. No subprocess, host, remote or schedule."""
    from conftest import PLUGIN
    from factory_cli import focus, waker
    from factory_cli.common import Context

    fixture(project)
    focus_on(cli, project)
    ctx = Context(project=project, plugin_root=PLUGIN)
    seen = []
    monkeypatch.setattr(waker, "_launch", lambda ctx, cmd, name: seen.append(cmd) or 123)
    monkeypatch.setattr(waker, "_sync", lambda ctx: {})
    monkeypatch.setattr(waker, "_alive", lambda pid: False)
    monkeypatch.setattr(waker, "_reap", lambda pid: False)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    waker.beat(ctx, HOST, "stop")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T01:00:00Z")
    first = waker.wake(ctx, None, 20, 10)
    assert first["ticket"] == "prepare"
    assert focus.read(ctx, first["session"]) == "goal"
    assert "--ticket goal" in seen[0]
    set_phase(project, "prepare", "done")
    # The previous launch may die before sending its first heartbeat.
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T02:00:00Z")
    second = waker.wake(ctx, None, 20, 10)
    assert second["ticket"] == "goal" and focus.read(ctx, second["session"]) == "goal"
    set_phase(project, "goal", "done")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T02:05:00Z")
    waker.beat(ctx, None, "stop")
    for hour in ("03", "04"):
        monkeypatch.setenv("FACTORY_NOW", f"2026-01-01T{hour}:00:00Z")
        assert waker.wake(ctx, None, 20, 10)["action"] == "none"
    assert len(seen) == 2


def test_resume_reports_ignored_job_without_certifying_or_restarting_it(cli, project):
    from test_stop_continue import own, setup_committed, TICKET, SESSION

    setup_committed(cli, project)
    own(cli, project)
    event = json.dumps({"session_id": HOST, "source": "compact"})
    def note():
        return cli(project, "status", "--hook", stdin=event)[1]["hookSpecificOutput"]["additionalContext"]

    job = ("run", "job", TICKET, "--job", "batch-5", "--session", SESSION, "--state")
    assert cli(project, *job, "started", env=OWNER)[0] == 0
    started = note()
    assert "batch-5" in started and "unknown" in started
    assert cli(project, *job, "finished", "--exit-code", "0", env=OWNER)[0] == 0
    finished = note()
    assert "batch-5 finished" in finished and "exit 0" in finished and "last verdict none" in finished


def test_focused_stop_recovers_the_label_for_an_owned_prerequisite(cli, project):
    from test_next import create

    fixture(project)
    focus_on(cli, project)
    create(project, cli, "prepare", "2026-01-01T00:00:00Z")
    assert cli(project, "run", "claim", "prepare", "--session", "other-label", env=OWNER)[0] == 0
    reason = stop(cli, project, env=ALONE)["reason"]
    assert "factory next --ticket goal --session other-label" in reason
    assert nxt(project, cli, "--ticket", "goal", "--session", "other-label", env=OWNER)["ticket"] == "prepare"


@pytest.mark.parametrize("worker", ["night shift", "-overnight", "prior<session>", "tuesday's worker"])
def test_recovery_commands_can_select_the_claimed_prerequisite(cli, project, worker):
    import shlex

    from test_next import create

    fixture(project)
    focus_on(cli, project)
    create(project, cli, "prepare", "2026-01-01T00:00:00Z")
    assert cli(project, "run", "claim", "prepare", f"--session={worker}", env=OWNER)[0] == 0
    assert cli(project, "run", "job", "prepare", f"--session={worker}", "--job", "labels",
               "--state", "started", env=OWNER)[0] == 0
    event = json.dumps({"session_id": HOST, "source": "resume"})
    status = cli(project, "status", "--hook", stdin=event, env=OWNER)[1]
    compact = cli(project, "checkpoint", "--hook", stdin=event, env=OWNER)[1]
    reason = stop(cli, project, env=ALONE | OWNER)["reason"]
    for note in [status["hookSpecificOutput"]["additionalContext"], compact["resume"], reason]:
        args = note.split("Run factory next ", 1)[1].split(". If none", 1)[0].removesuffix(".")
        picked = nxt(project, cli, *shlex.split(args), env=OWNER)
        assert picked["ticket"] == "prepare" and "labels" in picked["reason"]


def test_event_only_resume_orders_claims_by_age_and_skips_the_spent_worker(cli, project, monkeypatch):
    import shlex

    from conftest import PLUGIN
    from factory_cli import autopilot, fuel
    from factory_cli.common import Context
    from test_next import create

    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    _imported(project, "goal", after="apple,pear,plum")
    for fruit in ("apple", "pear", "plum"):
        _imported(project, fruit)
    focus_on(cli, project)
    for day, fruit in enumerate(("pear", "apple"), 1):
        create(project, cli, fruit, f"2025-12-0{day}T00:00:00Z")
        assert cli(project, "run", "claim", fruit, "--session", "pick-" + fruit, env=OWNER)[0] == 0
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    ctx = Context(project=project, plugin_root=PLUGIN)
    autopilot.mark(ctx, HOST)

    def selected():
        # The hook carries the host only in its event. The printed command runs under that host.
        event = json.dumps({"session_id": HOST, "source": "resume"})
        text = cli(project, "status", "--hook", stdin=event)[1]["hookSpecificOutput"]["additionalContext"]
        args = text.split("Run factory next ", 1)[1].split(". If none", 1)[0]
        return shlex.split(args)[-1], nxt(project, cli, *shlex.split(args), env=OWNER)["ticket"]

    assert selected() == ("pick-pear", "pear")
    fuel.settle(ctx, "first", 10, "pear")
    assert selected() == ("pick-apple", "apple")
    assert nxt(project, cli, "--ticket", "goal", "--session", "visitor", env=OWNER)["ticket"] == "plum"
    assert cli(project, "run", "release", "apple", "--session", "pick-apple", env=OWNER)[0] == 0
    assert selected() == (HOST, "apple")


def test_invalid_focus_document_cannot_dispatch_an_unrelated_ticket(cli, project):
    fixture(project)
    focus_on(cli, project)
    (project / ".factory/cache/focus.json").write_text('{"schema":1,"sessions":{"cc-1":"../bad"}}')
    assert cli(project, "next", env=OWNER)[1]["error"]["code"] == "corrupt_state"
    assert stop(cli, project, env=ALONE) is None
    output = cli(project, "status", "--hook", stdin=json.dumps({"session_id": HOST}))[1]
    assert "focus is unreadable" in output["hookSpecificOutput"]["additionalContext"]


def test_old_active_claim_gets_a_handoff_warning_instead_of_an_unrelated_build(cli, project):
    from test_stop_continue import own, setup_committed, TICKET

    setup_committed(cli, project)
    own(cli, project)
    fixture(project)
    focus_on(cli, project)
    event = json.dumps({"session_id": HOST, "source": "compact"})
    text = cli(project, "status", "--hook", stdin=event)[1]["hookSpecificOutput"]["additionalContext"]
    assert f"Resume run {TICKET}:" not in text
    assert "goal" in text and TICKET in text
    result = stop(cli, project, env=ALONE)
    assert result["decision"] == "block" and "handoff" in result["reason"]
    assert "goal" in result["reason"] and TICKET in result["reason"]
    assert stop(cli, project, {"stop_hook_active": True}, ALONE) is None


@pytest.mark.parametrize("ready", [True, False])
def test_new_prerequisite_stops_direct_instructions_to_continue_a_blocked_run(cli, project, ready):
    from test_stop_continue import own, setup_committed, TICKET

    setup_committed(cli, project)
    own(cli, project)
    _imported(project, TICKET, after="prepare")
    if ready:
        _imported(project, "prepare")
    focus_on(cli, project, TICKET)
    expected = "prepare" if ready else None
    assert nxt(project, cli, env=OWNER)["ticket"] == expected
    result = stop(cli, project, env=ALONE)
    if ready:
        assert "prepare" in result["reason"]
    else:
        assert result is None
    event = json.dumps({"session_id": HOST, "source": "compact"})
    text = cli(project, "status", "--hook", stdin=event)[1]["hookSpecificOutput"]["additionalContext"]
    assert f"Resume run {TICKET}:" not in text
    assert f"factory next --ticket {TICKET}" in text


def test_uncollected_job_is_visible_after_a_release_and_a_new_owner(cli, project):
    from test_stop_continue import own, setup_committed, TICKET, SESSION

    setup_committed(cli, project)
    own(cli, project)
    assert cli(project, "run", "job", TICKET, "--job", "batch-6", "--state", "started",
               "--session", SESSION, env=OWNER)[0] == 0
    assert cli(project, "run", "release", TICKET, "--session", SESSION, env=OWNER)[0] == 0
    picked = nxt(project, cli, "--session", "fresh", "--ticket", TICKET, env={"CLAUDE_CODE_SESSION_ID": "fresh"})
    assert picked["ticket"] == TICKET
    assert "batch-6" in picked["reason"] and "unknown" in picked["reason"]


def test_unattended_alias_cannot_clear_someone_elses_goal(cli, project):
    fixture(project)
    focus_on(cli, project)
    code, data, _ = cli(project, "focus", "--clear", "--session", HOST, env=ALONE)
    assert code == 1 and data["error"]["code"] == "no_session"
    assert cli(project, "focus", env=OWNER)[1]["ticket"] == "goal"


def test_an_unrelated_queue_write_does_not_buy_another_focused_continuation(cli, project):
    fixture(project)
    focus_on(cli, project)
    assert stop(cli, project, env=ALONE)["decision"] == "block"
    folder = project / ".factory/queue"
    folder.mkdir(exist_ok=True)
    (folder / "unrelated.json").write_text('{"schema":1}')
    assert stop(cli, project, {"stop_hook_active": True}, ALONE) is None
    set_phase(project, "prepare", "done")
    resumed = stop(cli, project, {"stop_hook_active": True}, ALONE)
    assert resumed["decision"] == "block" and "ticket goal" in resumed["reason"]


def test_focused_resume_checks_a_changed_goal_before_work_on_a_prerequisite(cli, project):
    from test_first_run import set_up

    set_up(cli, project)
    fixture(project)
    focus_on(cli, project)

    def run(*args, event=None):
        code, data, out = cli(project, *args, env=OWNER, stdin=json.dumps(event) if event else None)
        assert code == 0, out
        return data

    run("begin", "prepare", "--session", "early shift", "--lane", "fast")
    event = {"session_id": HOST, "cwd": str(project), "source": "resume"}

    def notes():
        return (run("status", "--hook", event=event)["hookSpecificOutput"]["additionalContext"],
                run("checkpoint", "--hook", event=event)["resume"])

    def decide(ticket, text, *args):
        return run("intent", "append", "--type", "decision", "--ticket", ticket, "--text", text, *args)["id"]

    other = decide("a-older", "private sibling")
    decide("a-older", "private update", "--supersedes", other)
    first = decide("goal", "private requirement")
    decide("goal", "private correction", "--supersedes", first, "--pending")
    cue = "sstack intent show privately before continuing prepare"
    assert all(cue not in note for note in notes())
    decide("goal", "private correction", "--supersedes", first)
    for note in notes():
        assert note.count(cue) == 1 and note.index(cue) < note.index("finish the change")
        assert "decision for goal changed" in note and "factory verify prepare --session 'early shift'" in note
        assert "private correction" not in note and "private requirement" not in note
    run("focus", "--clear")
    assert all(cue not in note for note in notes())


def test_resume_uses_one_run_inventory_and_refreshes_after_a_focus_change(cli, project):
    from unittest.mock import patch
    from conftest import PLUGIN
    from factory_cli import resume, runs
    from factory_cli.common import Context

    fixture(project)
    ctx = Context(project, PLUGIN)
    with patch.object(runs, "list_runs", wraps=runs.list_runs) as history:
        assert "Stay on goal" not in resume.notes(ctx, HOST, str(project))
        assert history.call_count == 1
        focus_on(cli, project)
        assert "Stay on goal goal" in resume.notes(ctx, HOST, str(project))
        assert history.call_count == 2


def test_broken_run_cannot_masquerade_as_a_queue_warning_on_resume(cli, project):
    from test_status import set_up

    path = set_up(project) / "runs" / "broken.json"
    fixture(project)
    event = json.dumps({"session_id": HOST, "cwd": str(project), "source": "resume"})
    for focused in (False, True):
        if focused:
            focus_on(cli, project)
        path.write_text("not json")
        status = cli(project, "status", "--hook", stdin=event)[1]["hookSpecificOutput"]["additionalContext"]
        assert "factory doctor" in status and "Session queue is unreadable" not in status
        code, result, _ = cli(project, "checkpoint", "--hook", stdin=event)
        assert code == 1 and result["error"]["code"] == "corrupt_json"
        path.unlink()
        assert cli(project, "checkpoint", "--hook", stdin=event)[0] == 0
