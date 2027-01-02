"""Tests for `factory next` (ARCHITECTURE.md AD-16): which ticket the loop works on next."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import PLUGIN, RED, git
from test_ticket_meta import set_phase

LATER = {"FACTORY_NOW": "2026-01-01T02:00:00Z"}  # past the default 60-minute lease


def commit_all(project: Path) -> None:
    git(project, "add", "-A")
    git(project, "commit", "-qm", "set up")


def create(project: Path, cli, ticket: str, at: str) -> None:
    code, _, out = cli(project, "run", "create", ticket, "--branch", f"b-{ticket}",
                       "--base-sha", "abc123", env={"FACTORY_NOW": at})
    assert code == 0, out


def claim(project: Path, cli, ticket: str, session: str) -> None:
    code, _, out = cli(project, "run", "claim", ticket, "--session", session)
    assert code == 0, out


def park(project: Path, cli, ticket: str) -> None:
    claim(project, cli, ticket, "s-park")
    for phase, extra in (("intake", ()), ("parked", ("--question", "Which API?"))):
        code, _, out = cli(project, "run", "advance", ticket, phase, "--session", "s-park", *extra)
        assert code == 0, out
    cli(project, "run", "release", ticket, "--session", "s-park")


def freeze(project: Path, cli, ticket: str) -> None:
    examples = project / ".factory" / "tickets" / ticket / "examples"
    examples.mkdir(parents=True)
    (examples / "accept-basic.md").write_text(RED)
    (examples / "reject-basic.md").write_text(RED)
    code, _, out = cli(project, "freeze", ticket)
    assert code == 0, out


def nxt(project: Path, cli, *extra: str, env: dict | None = None) -> dict:
    code, data, out = cli(project, "next", *extra, env=env)
    assert code == 0, out
    return data


def test_oldest_run_first_not_id_order(project, cli):
    create(project, cli, "B", "2026-01-01T00:00:00Z")
    create(project, cli, "A", "2026-01-01T00:05:00Z")
    data = nxt(project, cli)
    assert data["ticket"] == "B"
    assert set(data) == {"ticket", "reason"}


def test_parked_run_is_skipped(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    create(project, cli, "B", "2026-01-01T00:05:00Z")
    park(project, cli, "A")
    assert nxt(project, cli)["ticket"] == "B"


@pytest.mark.parametrize("wait", ["ci_pending", "merge_ready"])
def test_preview_reads_rulings_only_for_waits_and_rechecks_after_a_change(project, monkeypatch, wait):
    from factory_cli import assume, intent, next as scheduler, runs
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    entries = [{"id": "I1", "type": "decision", "text": "Keep case"}]
    reads = []

    def read(ctx):
        reads.append(ctx)
        return entries

    monkeypatch.setattr(intent, "read_entries", read)
    history = [{"event": assume.STRUCK, "detail": {"text": "Fold case", "instead": "Keep case"}}]
    run = {"ticket": "a", "phase": "integrate", "history": history}
    history.append({"event": "advanced", "phase": "verify", "detail": assume.verification_basis(ctx, run)})
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    records = [run, {**run, "ticket": "b", "history": history.copy()}]
    monkeypatch.setattr(runs, "list_runs", lambda ctx: records)
    reads.clear()
    assert scheduler.preview(ctx, None, None)["ticket"] == "a"
    assert not reads

    history.append({"event": wait, "detail": {"pr": 7} if wait == "ci_pending" else {}})
    assert scheduler.preview(ctx, None, None)["ticket"] == "b"
    entries.append({"id": "I2", "type": "decision", "text": "Fold case", "supersedes": ["I1"]})
    assert scheduler.preview(ctx, None, None)["ticket"] == "a"


def test_merge_waits_share_branch_discovery_for_one_selection(project, monkeypatch):
    from factory_cli import next as scheduler, runs, setup_commit
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    monkeypatch.setenv("FACTORY_UNATTENDED", "1")
    records = []
    monkeypatch.setattr(runs, "list_runs", lambda ctx: records)
    reads = []
    branches = setup_commit.branches

    def counted(ctx):
        reads.append(ctx)
        return branches(ctx)

    monkeypatch.setattr(setup_commit, "branches", counted)
    assert scheduler.preview(ctx, None, None)["ticket"] is None and not reads
    for ticket in ("a", "b"):
        git(project, "switch", "-qc", f"factory/{ticket}", "main")
        git(project, "commit", "-qm", ticket, "--allow-empty")
        event = {"event": "merge_ready", "detail": {"lane_head": git(project, "rev-parse", "HEAD")}}
        records.append({"ticket": ticket, "phase": "integrate", "history": [event]})
    waiting = scheduler.preview(ctx, None, None)
    assert waiting["ticket"] is None and "2 verified" in waiting["reason"]
    assert reads == [ctx]
    git(project, "branch", "dev", "factory/b")
    assert scheduler.preview(ctx, None, None)["ticket"] == "b"
    assert reads == [ctx, ctx, ctx]  # Second scan and its fresh winner check.


@pytest.mark.parametrize("fallback", [None, "other"])
def test_wake_rechecks_the_winner_after_the_integration_branch_disappears(project, monkeypatch, fallback):
    from factory_cli import next as scheduler, runs, setup_commit
    from factory_cli.common import Context

    ready = [{"event": "merge_ready"}]
    records = [{"ticket": "a", "phase": "integrate", "history": ready, "unattended": True},
               {"ticket": "b", "phase": "integrate", "history": ready}]
    if fallback:
        records.append({"ticket": fallback, "phase": "build", "branch": "main"})
    monkeypatch.setattr(runs, "list_runs", lambda ctx: records)
    git(project, "branch", "dev")
    branches = setup_commit.branches

    def changing(ctx):
        tips = branches(ctx)
        if "dev" in tips[0]:
            git(project, "branch", "-m", "dev", "review")
        return tips

    monkeypatch.setattr(setup_commit, "branches", changing)
    picked = scheduler.pick(Context(project, PLUGIN), for_wake=True)
    assert picked["ticket"] == fallback


def test_live_claim_by_another_session_is_skipped(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    create(project, cli, "B", "2026-01-01T00:05:00Z")
    claim(project, cli, "A", "other")
    assert nxt(project, cli, "--session", "me")["ticket"] == "B"


def test_own_live_claim_stays_workable(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "me")
    assert nxt(project, cli, "--session", "me")["ticket"] == "A"


def test_expired_claim_is_eligible(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "other")
    assert nxt(project, cli, "--session", "me", env=LATER)["ticket"] == "A"


def _imported(project, ticket: str, after: str = "") -> None:
    folder = project / ".factory" / "tickets" / ticket
    folder.mkdir(parents=True, exist_ok=True)
    front = f"---\nafter: [{after}]\n---\n" if after else ""
    (folder / "ticket.md").write_text(f"{front}Do {ticket}.\n", encoding="utf-8")


def test_an_imported_ticket_without_examples_is_offered_after_frozen_ones(project, cli):
    _imported(project, "b-imported")
    _imported(project, "c-later", after="b-imported")
    code, data, _ = cli(project, "next")
    assert code == 0 and data["ticket"] == "b-imported", data
    assert "factory begin b-imported" in data["reason"] and "--lane" not in data["reason"]
    lock_dir = project / ".factory" / "tickets" / "a-frozen"
    lock_dir.mkdir(parents=True)
    (lock_dir / "examples.lock").write_text("{}", encoding="utf-8")
    assert cli(project, "next")[1]["ticket"] == "a-frozen"


def test_a_begun_imported_ticket_is_not_offered_again(project, cli):
    _imported(project, "t1")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    commit_all(project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--ask", "Do t1.")
    assert code == 0, data
    code, data, _ = cli(project, "next", "--session", "s2")
    assert data["ticket"] is None and "claimed by other live sessions" in data["reason"]


def test_the_next_reason_never_carries_ticket_text(project, cli):
    _imported(project, "t1")
    reason = cli(project, "next")[1]["reason"]
    assert "Do t1." not in reason and "--ask" not in reason


def test_begin_reads_an_imported_ticket_from_disk_without_ask(project, cli):
    _imported(project, "t1")
    code, data, _ = cli(project, "setup")
    assert code == 0, data
    commit_all(project)
    code, data, _ = cli(project, "begin", "t1", "--session", "s1", "--lane", "fast")
    assert (code, data["phase"], data["created_ticket"]) == (0, "build", False), data


def test_begin_without_ask_or_ticket_file_is_refused(project, cli):
    cli(project, "setup")
    code, data, _ = cli(project, "begin", "t9", "--session", "s1")
    assert (code, data["error"]["code"]) == (1, "invalid_ask")


def test_frozen_ticket_without_run(project, cli):
    freeze(project, cli, "T9")
    data = nxt(project, cli)
    assert data["ticket"] == "T9"
    assert "run create" in data["reason"]


def test_runs_come_before_fresh_tickets(project, cli):
    freeze(project, cli, "A0")
    create(project, cli, "Z", "2026-01-01T00:00:00Z")
    assert nxt(project, cli)["ticket"] == "Z"


def test_frozen_ticket_with_finished_run_is_not_offered(project, cli):
    freeze(project, cli, "T1")
    create(project, cli, "T1", "2026-01-01T00:00:00Z")
    park(project, cli, "T1")
    assert nxt(project, cli)["ticket"] is None


def test_none_names_parked_runs(project, cli):
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    park(project, cli, "A")
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "parked" in data["reason"] and "A" in data["reason"]


def test_none_on_empty_project(project, cli):
    data = nxt(project, cli)
    assert data == {"ticket": None, "reason": "no workable ticket"}


# ---- one named outcome (AD-16) ----

def test_an_older_unrelated_run_wins_the_ordinary_queue(project, cli):
    create(project, cli, "older", "2026-01-01T00:00:00Z")
    _imported(project, "goal")
    assert nxt(project, cli)["ticket"] == "older"


def test_scope_is_per_call_and_can_switch_without_claiming(project, cli):
    create(project, cli, "older", "2026-01-01T00:00:00Z")
    _imported(project, "goal")
    _imported(project, "other")
    before = nxt(project, cli)
    for target in ("goal", "other", "goal"):
        data = nxt(project, cli, "--ticket", target, "--session", "me")
        assert data["ticket"] == target and f"factory begin {target} --session me" in data["reason"]
    assert nxt(project, cli) == before


def test_scope_walks_the_chain_then_returns_to_the_goal(project, cli):
    set_phase(project, "unrelated", "build")
    _imported(project, "goal", after="middle")
    _imported(project, "middle", after="base")
    freeze(project, cli, "base")
    scope = ("--ticket", "goal")
    assert nxt(project, cli, *scope)["ticket"] == "base"
    set_phase(project, "base", "done")
    assert nxt(project, cli, *scope)["ticket"] == "middle"
    git(project, "commit", "-q", "--allow-empty", "-m", "Merge factory/middle (middle) into dev")
    assert nxt(project, cli, *scope)["ticket"] == "goal"


def test_scope_preserves_pick_order_across_sibling_prerequisites(project, cli):
    _imported(project, "goal", after="imported, frozen, newer, older")
    _imported(project, "imported")
    freeze(project, cli, "frozen")
    create(project, cli, "newer", "2026-01-01T00:05:00Z")
    create(project, cli, "older", "2026-01-01T00:00:00Z")
    scope = ("--ticket", "goal")
    for expected in ("older", "newer", "frozen", "imported", "goal"):
        assert nxt(project, cli, *scope)["ticket"] == expected
        set_phase(project, expected, "done")


def test_scope_stops_on_a_cycle_and_unknown_dependency(project, cli):
    _imported(project, "unrelated")
    _imported(project, "goal", after="base, missing")
    _imported(project, "base", after="goal")
    data = nxt(project, cli, "--ticket", "goal")
    assert data["ticket"] is None and "offer" not in data
    assert "goal (after base, missing)" in data["reason"] and "base (after goal)" in data["reason"]


@pytest.mark.parametrize("state", ["parked", "closed", "done", "landed", "invalid", "unknown"])
def test_scope_stops_at_unavailable_work_without_following_its_links(project, cli, state):
    rule(project, cli)
    _imported(project, "unrelated")
    _imported(project, "goal", after="base")
    if state != "unknown":
        _imported(project, "base", after="unrelated, base" if state == "invalid" else "unrelated")
    if state in ("parked", "closed", "done"):
        set_phase(project, "base", state)
    if state == "landed":
        git(project, "commit", "-q", "--allow-empty", "-m", "Merge factory/base (base) into dev")
    stopped = nxt(project, cli, "--ticket", "base")
    assert stopped["ticket"] is None and "offer" not in stopped
    assert "base" in stopped["reason"] and state in stopped["reason"]
    scoped = nxt(project, cli, "--ticket", "goal")
    assert scoped["ticket"] == ("goal" if state in ("done", "landed") else None)
    assert "offer" not in scoped


def test_scope_rejects_an_invalid_ticket_id(project, cli):
    code, data, _ = cli(project, "next", "--ticket", "../bad")
    assert (code, data["error"]["code"]) == (1, "invalid_ticket")


def test_scope_respects_a_live_claim_and_the_callers_session(project, cli):
    _imported(project, "unrelated")
    create(project, cli, "goal", "2026-01-01T00:00:00Z")
    claim(project, cli, "goal", "owner")
    data = nxt(project, cli, "--ticket", "goal", "--session", "me")
    assert data["ticket"] is None and "claimed by other" in data["reason"]
    assert nxt(project, cli, "--ticket", "goal", "--session", "owner")["ticket"] == "goal"


def test_scope_honours_the_run_and_day_caps(project, cli):
    set_phase(project, "goal", "build")
    path = project / ".factory" / "autopilot" / "fuel.json"
    path.parent.mkdir(exist_ok=True)
    for ledger, reason in (({"runs": {"goal": {"usd": 100}}}, "spent their fuel"),
                           ({"days": {"2026-01-01": {"usd": 100}}}, "today's fuel")):
        path.write_text(json.dumps(ledger))
        data = nxt(project, cli, "--ticket", "goal", env={"FACTORY_UNATTENDED": "1"})
        assert data["ticket"] is None and reason in data["reason"]


def test_scope_keeps_pull_request_waits_and_reviews_local(project, cli):
    _imported(project, "other")
    set_phase(project, "goal", "integrate")
    path = project / ".factory" / "runs" / "goal.json"
    record = json.loads(path.read_text())
    record["history"].append({"event": "ci_pending", "detail": {"pr": 7}})
    path.write_text(json.dumps(record))
    waiting = nxt(project, cli, "--ticket", "goal")
    assert waiting["ticket"] is None and "merge queue" in waiting["reason"]
    prs = project / ".factory" / "autopilot" / "prs.json"
    prs.parent.mkdir(exist_ok=True)
    prs.write_text(json.dumps({"prs": {"goal": {"pr": 7, "review": True}}}))
    assert nxt(project, cli, "--ticket", "other")["ticket"] == "other"
    review = nxt(project, cli, "--ticket", "goal", "--session", "me")
    assert review == nxt(project, cli, "--session", "me")
    assert review["reason"].startswith("pr_review") and "--session me" in review["reason"]

    # A pending review still belongs to the goal once the dependency is settled.
    _imported(project, "goal", after="base")
    waiting = nxt(project, cli, "--ticket", "goal")
    assert waiting["ticket"] is None and "after base" in waiting["reason"]
    _imported(project, "base")
    assert nxt(project, cli, "--ticket", "goal")["ticket"] == "base"
    set_phase(project, "base", "done")
    assert nxt(project, cli, "--ticket", "goal", "--session", "me") == review


# ---- the offer beside an empty backlog (H102) ----

def rule(project: Path, cli) -> None:
    code, _, out = cli(project, "intent", "append", "--type", "decision", "--source", "prompt", "--text", "Dates are written as 24 December.")
    assert code == 0, out


def finish(project: Path, cli, ticket: str, session: str) -> None:
    create(project, cli, ticket, "2026-01-01T00:00:00Z")
    claim(project, cli, ticket, session)
    for phase, extra in (("intake", ()), ("parked", ("--question", "Still wanted?")), ("closed", ())):
        code, _, out = cli(project, "run", "advance", ticket, phase, "--session", session, *extra)
        assert code == 0, out


def test_an_empty_backlog_ends_with_an_offer(project, cli):
    rule(project, cli)
    data = nxt(project, cli)
    assert data["ticket"] is None
    assert "one fresh factory:ahead agent" in data["offer"] and "Begin none of them" in data["offer"]


def test_offer_when_the_only_ticket_already_landed_elsewhere(project, cli):
    rule(project, cli)
    _imported(project, "base")
    git(project, "commit", "-q", "--allow-empty", "-m", "Merge factory/base (base) into dev")
    result = nxt(project, cli)
    assert result["ticket"] is None and "landed" in result["reason"]
    assert "offer" in result


def test_no_offer_while_a_question_waits_for_the_director(project, cli):
    rule(project, cli)
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    park(project, cli, "A")
    assert "offer" not in nxt(project, cli)


@pytest.mark.parametrize("event,reason", [
    ("ci_pending", "merge queue"), ("check_rerun", "merge queue"),
    ("merge_queued", "merge queue"), ("merge_ready", "merge authority"),
])
def test_no_offer_until_the_last_release_wait_ends(project, cli, event, reason):
    rule(project, cli)
    set_phase(project, "release", "integrate")
    path = project / ".factory" / "runs" / "release.json"
    record = json.loads(path.read_text())
    record["unattended"] = True
    record["history"].append({"event": event, "detail": {"pr": 7}})
    path.write_text(json.dumps(record))
    waiting = nxt(project, cli)
    assert waiting["ticket"] is None and reason in waiting["reason"]
    assert "offer" not in waiting
    set_phase(project, "release", "done")
    assert "offer" in nxt(project, cli)


def test_no_offer_while_another_session_works(project, cli):
    rule(project, cli)
    create(project, cli, "A", "2026-01-01T00:00:00Z")
    claim(project, cli, "A", "s-other")
    assert "offer" not in nxt(project, cli, "--session", "s-mine")


def test_a_project_can_turn_the_offer_off(project, cli):
    rule(project, cli)
    (project / ".factory" / "overrides.toml").write_text("[session]\noffer = false\n", encoding="utf-8")
    assert "offer" not in nxt(project, cli)


def test_no_offer_where_nobody_answers(project, cli):
    rule(project, cli)
    assert "offer" not in nxt(project, cli, env={"CLAUDE_CODE_ENTRYPOINT": "sdk-cli"})


def test_an_unattended_session_offers_only_after_work_of_its_own(project, cli):
    """One that a schedule wakes for nothing would spend an agent every hour."""
    rule(project, cli)
    finish(project, cli, "A", "s-night")
    alone = {"FACTORY_UNATTENDED": "1"}
    assert "offer" not in nxt(project, cli, "--session", "s-later", env=alone)
    assert "offer" in nxt(project, cli, "--session", "s-night", env=alone)


def test_the_agent_that_names_what_comes_next_runs_on_the_model_it_was_measured_with():
    head = (PLUGIN / "agents" / "ahead.md").read_text(encoding="utf-8").split("---")[1]
    assert "\nmodel: opus\n" in head and "\neffort: high\n" in head and "\ntools: Read, Grep, Glob, Bash\n" in head


def test_selection_stops_reading_metadata_at_the_first_ready_ticket(project, monkeypatch):
    from factory_cli import next as scheduler, tickets
    from factory_cli.common import Context

    reads = []
    def meta(ctx, key):
        reads.append(key)
        return {"after": ["missing"] if key == "a" else []}

    monkeypatch.setattr(tickets, "meta", meta)
    monkeypatch.setattr(scheduler, "_imported_without_run", lambda *_: ["a", "b", "c"])
    assert scheduler.preview(Context(project, PLUGIN), None, None)["ticket"] == "b"
    assert reads == ["a", "b"]


def test_changed_goal_reaches_selected_prerequisite_privately(cli, project):
    from test_first_run import set_up

    set_up(cli, project)
    _imported(project, "trip", "route")
    _imported(project, "route")
    session = ("--session", "owner")

    def run(*args):
        code, data, out = cli(project, *args)
        assert code == 0, out
        return data

    def decide(text, *args):
        return run("intent", "append", "--type", "decision", "--ticket", "trip", "--text", text, *args)["id"]

    run("focus", *session, "--ticket", "trip")
    run("begin", "route", *session, "--lane", "fast")
    first = decide("Include the private address.")
    before = run("next", *session)
    assert before["ticket"] == "route" and "intent show" not in before["reason"]
    same = decide("Include the private address.", "--supersedes", first)
    assert run("next", *session) == before
    decide("Omit the private address.", "--supersedes", same)
    picked = run("next", *session)
    status = run("status", "--work", *session)
    named = run("assignment", "trip", *session)["dependencies"]["selection"]
    assert picked["ticket"] == status["selection"]["ticket"] == named["ticket"] == "route"
    assert json.dumps(status).count("intent show") == 1
    for cue in (picked["reason"], status["action"], named["reason"]):
        assert "trip" in cue and "intent show" in cue
    assert "private address" not in json.dumps([picked, status, named])
    assert "intent show" not in run("next", "--ticket", "route")["reason"]


def test_goal_review_follows_only_the_selected_dependency_path_once(project, monkeypatch):
    from factory_cli import intent, next as scheduler
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    scope = {"tour": ["map", "food"], "map": ["roads"], "roads": [], "food": []}
    log = [
        {"id": "I1", "type": "decision", "source": "developer", "text": "food: Old."},
        {"id": "I2", "type": "decision", "source": "developer", "text": "food: New.", "supersedes": ["I1"]},
    ]
    reads = []

    def read(ctx):
        reads.append(ctx)
        return log

    monkeypatch.setattr(intent, "read_entries", read)
    assert not scheduler.goal_review(ctx, "tour", "roads", scope, [])
    log.extend([
        {"id": "I3", "type": "decision", "source": "developer", "text": "map: Old."},
        {"id": "I4", "type": "decision", "source": "developer", "text": "map: New.", "supersedes": ["I3"]},
    ])
    cue = scheduler.goal_review(ctx, "tour", "roads", scope, [])
    assert "map" in cue and "roads" in cue and "food" not in cue
    assert len(reads) == 2


def test_goal_review_includes_the_branch_begin_will_restore(cli, project):
    from test_first_run import set_up

    set_up(cli, project)
    _imported(project, "trip", "route")
    _imported(project, "route")

    def run(*args):
        code, data, out = cli(project, *args)
        assert code == 0, out
        return data

    decision = ("intent", "append", "--type", "decision", "--ticket", "trip", "--text")
    original = run(*decision, "Use the full address.")["id"]
    commit_all(project)
    run("begin", "route", "--session", "owner", "--lane", "fast")
    run(*decision, "Use only the postcode.", "--supersedes", original)
    commit_all(project)
    run("run", "release", "route", "--session", "owner")
    git(project, "switch", "-q", "main")
    args = ("--ticket", "trip", "--session", "relief")
    for cue in (run("next", *args)["reason"], run("status", "--work", *args)["action"],
                run("assignment", "trip", "--session", "relief")["dependencies"]["selection"]["reason"]):
        assert "trip" in cue and "after restoring route" in cue and "intent show" in cue
        assert "postcode" not in cue
    assert git(project, "branch", "--show-current").strip() == "main"
    run(*decision, "Check the district.")
    uncertain = run("next", *args)["reason"]
    assert "after restoring route" in uncertain and "changed" not in uncertain and "district" not in uncertain


def test_review_walks_shared_decision_history_once_per_source_and_refreshes(project, monkeypatch):
    from factory_cli import intent, next as scheduler
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    names = [f"job-{i}" for i in range(32)]
    scope = {name: names[i+1:i+2] for i, name in enumerate(names)}
    log = [{"id": f"I{i}", "type": "decision", "source": "developer", "text": f"{name}: old"}
           for i, name in enumerate(names)]
    original = intent.current
    visits = []

    def observe(entries):
        visits.append(len(entries))
        return original(entries)

    monkeypatch.setattr(intent, "read_entries", lambda _: log)
    monkeypatch.setattr(intent, "current", observe)
    args = (ctx, names[0], names[-1], scope, [])
    assert scheduler.goal_review(*args) == ""
    assert visits == [len(log)]
    log.append({"id": "I32", "type": "decision", "source": "developer", "text": "job-30: private change",
                "supersedes": ["I30"]})
    result = scheduler.goal_review(*args)
    assert "job-30" in result and "private change" not in result
    assert visits == [32, 33]


def test_path_review_preserves_priority_across_branches_and_carried_answers(project, monkeypatch):
    from factory_cli import intent, next as scheduler
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    scope = {"orders": ["build"], "build": ["leaf"], "leaf": []}
    local = [{"id": "I1", "type": "decision", "source": "prompt", "text": "build: old"},
             {"id": "I2", "type": "decision", "source": "developer", "text": "build: new", "supersedes": ["I1"]}]
    incoming = [{"id": "I2", "type": "decision", "source": "developer", "text": "private replacement",
                 "replacement_targets": [{"status": "active", "type": "decision", "text": "orders: old"}]}]
    monkeypatch.setattr(intent, "read_entries", lambda _: local)
    monkeypatch.setattr(intent, "branch_entries", lambda *_: incoming)
    args = (ctx, "orders", "leaf", scope, [{"ticket": "leaf", "branch": "factory/leaf"}])
    result = scheduler.goal_review(*args)
    assert "orders" in result and "after restoring leaf" in result and "private replacement" not in result
    incoming[0]["status"] = "pending"
    result = scheduler.goal_review(*args)
    assert "build" in result and "before continuing leaf" in result


def test_path_review_keeps_independent_lookups_for_partial_history(project, monkeypatch):
    from factory_cli import intent, next as scheduler
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    scope = {"orders": ["build"], "build": ["leaf"], "leaf": []}
    local = [{"id": "I1", "type": "decision", "source": "prompt", "text": "orders: old"},
             {"id": "I1", "type": "decision", "source": "prompt", "text": "build: old"},
             {"id": "I2", "type": "decision", "source": "developer", "text": "new", "supersedes": ["I1"]}]
    monkeypatch.setattr(intent, "read_entries", lambda _: local)
    args = (ctx, "orders", "leaf", scope)
    assert "orders" in scheduler.goal_review(*args, [])
    incoming = [local[1], local[2].copy()]
    monkeypatch.setattr(intent, "branch_entries", lambda *_: incoming)
    local.pop(0)
    for broken in (1, [{}]):
        local[1]["supersedes"] = broken
        result = scheduler.goal_review(*args, [{"ticket": "leaf", "branch": "factory/leaf"}])
        assert "build" in result and "after restoring leaf" in result


def test_path_review_keeps_both_successors_until_they_rejoin(project):
    from factory_cli import assume
    from factory_cli.common import Context

    ctx = Context(project, PLUGIN)
    log = [{"id": "I1", "type": "decision", "source": "prompt", "text": "orders: first"},
           {"id": "I2", "type": "decision", "source": "developer", "text": "build: second", "supersedes": ["I1"]},
           {"id": "I3", "type": "decision", "source": "developer", "text": "alternative", "supersedes": ["I1"]}]

    def check(expected):
        indexed = assume.ReviewLog.prepare(ctx, log, {"build", "orders"})
        for ticket in ("orders", "build"):
            record = {"ticket": ticket}
            actual = assume.replacement_rulings(ctx, record, indexed)
            assert actual == assume.replacement_rulings(ctx, record, log)
            if ticket == "orders":
                assert [row["id"] for row in actual] == expected

    check(["I2", "I3"])
    log.append({"id": "I4", "type": "decision", "source": "developer", "text": "agreed",
                "supersedes": ["I2", "I3"]})
    check(["I4"])
