"""A spent ticket cannot block a different eligible ticket, even when its PR needs attention."""

import json

import pytest

from conftest import PLUGIN
from factory_cli import focus, fuel, next as picker, waker
from factory_cli.common import Context
from test_authority import grant
from test_next import _imported, nxt
from test_ticket_meta import set_phase


@pytest.fixture
def ctx(project, monkeypatch):
    monkeypatch.delenv("FACTORY_UNATTENDED", raising=False)
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    monkeypatch.setattr(waker, "_sync", lambda ctx: {})
    monkeypatch.setattr(waker, "_launch", lambda ctx, command, name: 123)
    _imported(project, "other")
    return Context(project=project, plugin_root=PLUGIN)


def review(ctx, unattended):
    set_phase(ctx.project, "first", "integrate")
    path = ctx.state / "runs/first.json"
    record = json.loads(path.read_text())
    record["unattended"] = unattended
    record["history"].append({"event": "ci_pending", "detail": {"pr": 7}})
    path.write_text(json.dumps(record))
    prs = ctx.state / "autopilot/prs.json"
    prs.parent.mkdir(exist_ok=True)
    prs.write_text(json.dumps({"schema": 1, "prs": {"first": {"pr": 7, "review": True}}}))


@pytest.mark.parametrize("sticky", [False, True])
def test_review_priority_respects_the_run_cap(ctx, cli, sticky):
    review(ctx, sticky)
    env = {} if sticky else {"FACTORY_UNATTENDED": "1"}
    assert nxt(ctx.project, cli, env=env)["reason"].startswith("pr_review")
    fuel.settle(ctx, "prior", 10, "first")
    assert nxt(ctx.project, cli, env=env)["ticket"] == "other"
    scoped = nxt(ctx.project, cli, "--ticket", "first", env=env)
    assert scoped["ticket"] is None and "fuel" in scoped["reason"] and "offer" not in scoped
    if not sticky:
        assert nxt(ctx.project, cli)["ticket"] == "first"


@pytest.mark.parametrize("kind", ["review", "build", "imported", "frozen"])
def test_wake_skips_a_spent_ticket_even_before_its_first_unattended_claim(ctx, kind, monkeypatch):
    if kind == "review":
        review(ctx, False)
    elif kind == "build":
        set_phase(ctx.project, "first", "build")
    else:
        _imported(ctx.project, "first")
        if kind == "frozen":
            (ctx.state / "tickets/first/examples.lock").write_text("{}")
    fuel.settle(ctx, "prior", 10, "first")
    assert picker.pick(ctx)["ticket"] == "first"
    result = waker.wake(ctx, None, 20, 10)
    assert result.get("ticket") == "other" and result["action"] == "launched", result
    monkeypatch.setenv("FACTORY_UNATTENDED", "1")
    assert picker.preview(ctx, None, None)["ticket"] == picker.pick(ctx)["ticket"] == "other"


def test_spent_review_keeps_a_focused_wake_in_scope(ctx, monkeypatch):
    review(ctx, True)
    fuel.settle(ctx, "prior", 10, "first")
    focus.save(ctx, "prior", "first")
    waker.beat(ctx, "prior", "stop")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T01:00:00Z")
    result = waker.wake(ctx, None, 20, 10)
    assert result["action"] == "none" and "fuel" in result["reason"]


def test_spent_day_stops_a_wake_even_with_an_independent_ticket(ctx):
    review(ctx, False)
    fuel.settle(ctx, "prior", 50, "first")
    result = waker.wake(ctx, None, 20, 10)
    assert result["action"] == "none" and result["reason"].startswith("fuel spent")


def test_attended_picker_skips_a_sticky_review_only_until_the_next_utc_day(ctx, monkeypatch):
    review(ctx, True)
    set_phase(ctx.project, "other", "build")
    assert picker.pick(ctx)["ticket"] == "first"
    fuel.settle(ctx, "prior", 50, "unrelated")
    assert fuel.day_over(ctx) and not fuel.run_over(ctx, "first")
    assert picker.pick(ctx)["ticket"] == picker.preview(ctx, None, None)["ticket"] == "other"
    scoped = picker.pick(ctx, ticket="first")
    assert scoped["ticket"] is None and "today's fuel" in scoped["reason"] and "offer" not in scoped
    monkeypatch.setenv("FACTORY_NOW", "2026-01-02T00:00:00Z")
    assert picker.pick(ctx)["ticket"] == "first"


def test_turn_cap_allows_only_another_prerequisite_of_the_same_goal(ctx, monkeypatch):
    review(ctx, False)
    _imported(ctx.project, "goal", after="first, second")
    _imported(ctx.project, "second")
    grant(ctx.project, "[authority]\nturn_cap_run = 1\n")
    fuel.charge(ctx, {"session_id": "prior"}, ["first"])
    focus.save(ctx, "prior", "goal")
    waker.beat(ctx, "prior", "stop")
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T01:00:00Z")
    result = waker.wake(ctx, None, 20, 10)
    assert result.get("ticket") == "second" and focus.read(ctx, result["session"]) == "goal"
