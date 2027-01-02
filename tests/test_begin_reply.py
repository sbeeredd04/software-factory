"""An ordinary answer belongs to one question on the current fast build."""

import json

import pytest

from conftest import git
from test_first_run import set_up
from test_plan_approval import move, propose
from test_runs import LATER, S, T, advance, record_file
from test_runs_gates import ok

ANSWER = "Keep the original label."
WORKER = "returning"


def question(cli, project):
    return ok(cli(project, "run", "show", T, "--question"))


def parked(cli, project, release=True):
    set_up(cli, project)
    started = ok(cli(project, "begin", T, "--ask", "Fix the label.", "--session", S))
    assert started["phase"] == "build"
    ok(advance(cli, project, "parked"))
    if release:
        ok(cli(project, "run", "release", T, "--session", S))
    view = question(cli, project)
    assert (view["ticket"], view["phase"], view["question"]) == (T, "parked", "Which scope?")
    assert "history" not in view and isinstance(view["reply_id"], str) and view["reply_id"]
    return view["reply_id"]


def refused(cli, project, ref, *extra, answer=ANSWER, env=None):
    record = record_file(project)
    lock = record.with_suffix(".lock")

    def state():
        return record.read_bytes(), lock.read_bytes() if lock.exists() else None, git(project, "branch", "--show-current")

    before = state()
    code, data, _ = cli(project, "begin", T, "--reply", ref, answer, "--session", WORKER, *extra, env=env)
    assert code != 0 and data["error"]["code"], data
    assert state() == before
    return data["error"]["code"]


def test_reply_claims_and_resumes_with_context(cli, project):
    ref = parked(cli, project)
    before = ok(cli(project, "run", "show", T))
    resumed = ok(cli(project, "begin", T, "--reply", ref, ANSWER, "--session", WORKER, "--context"))
    assert (resumed["lane"], resumed["phase"], resumed["branch"]) == ("fast", "build", before["branch"])
    assert resumed["context"] == {"intent": ok(cli(project, "intent", "show")), "tests": ["python3 -m pytest -q"]}
    after = ok(cli(project, "run", "show", T))
    assert after["claim"]["session"] == WORKER and after["question"] is None
    assert after["attempts"] == before["attempts"] and after["budget"] == before["budget"]
    moves = [e for e in after["history"][len(before["history"]):] if e["event"] == "advanced"]
    assert [e["phase"] for e in moves] == ["ground", "plan", "build"]
    assert moves[0]["detail"]["from"] == "parked" and moves[0]["detail"]["answer"] == ANSWER
    assert not after.get("approved_plan")
    refused(cli, project, ref)


@pytest.mark.parametrize("boundary", ["Include", "Exclude"])
def test_resume_recovers_what_yes_meant_before_the_ruling_was_written(cli, project, boundary):
    set_up(cli, project)
    ok(cli(project, "begin", T, "--ask", "Fix the export cutoff.", "--session", S))
    prompt = f"{boundary} events at the cutoff?"
    asked = ok(cli(project, "ask", "--ticket", T, "--session", S, "--action", "Fix the export",
                   "--cost", "none", "--risk", "revert edit", "--default", "wait", "--yes-no", prompt))
    ref = question(cli, project)["reply_id"]
    ok(cli(project, "begin", T, "--session", S, "--reply", ref, "yes", "--context"))

    # The first worker vanished before it could record the decision in intent.
    args = ("--session", WORKER)
    status = ok(cli(project, "status", "--work", *args, env=LATER))
    assert status["runs"][0]["claim"] == "expired" and prompt not in json.dumps(status)
    assert "last_reply" not in ok(cli(project, "assignment", T, "--session", S, env=LATER))["run"]
    resumed = ok(cli(project, "begin", T, *args, "--context", env=LATER))
    assert resumed["phase"] == "build" and prompt not in json.dumps(resumed["context"]["intent"])
    view = ok(cli(project, "assignment", T, *args, env=LATER))
    assert view["execution"] == "owned" and view["run"]["question"] is None
    history = ok(cli(project, "run", "show", T, env=LATER))["history"]
    reply, = [e["detail"] for e in history if e["event"] == "advanced" and e["detail"]["from"] == "parked"]
    assert reply["answer"] == "yes" and reply.get("question") == asked["text"]
    assert view["run"]["last_reply"] == {"question": asked["text"], "answer": "yes"}
    other = ok(cli(project, "assignment", T, "--session", S, env=LATER))
    assert "last_reply" not in other["run"] and prompt not in json.dumps(other)
    brief = {"objective": "Export events", "criteria": ["Check boundary"], "protected": ["Keep ordering"],
             "remaining": ["Test boundary"], "next": "Check export"}
    ok(cli(project, "assignment", T, "--record", *args, stdin=json.dumps(brief), env=LATER))
    shared = ok(cli(project, "assignment", T, "--export", *args, env=LATER))
    assert shared["brief"] == brief and prompt not in json.dumps(shared)


def test_only_the_latest_return_from_parked_can_explain_an_answer(cli, project):
    first = parked(cli, project, release=False)
    ok(cli(project, "begin", T, "--session", S, "--reply", first, ANSWER))
    ok(move(cli, project, "parked", "--question", "Retain the old color?"))
    ok(move(cli, project, "ground", "--answer", "yes"))
    view = ok(cli(project, "assignment", T, "--session", S))
    assert view["run"]["last_reply"] == {"question": "Retain the old color?", "answer": "yes"}
    ok(cli(project, "begin", T, "--session", S))
    ok(move(cli, project, "parked", "--question", "Extend the budget?"))
    ok(move(cli, project, "ground", "--answer", "yes", "--max-attempts", "5"))
    assert "last_reply" not in ok(cli(project, "assignment", T, "--session", S))["run"]
    history = ok(cli(project, "run", "show", T))["history"]
    pairs = [(row["detail"]["question"], row["detail"]["answer"]) for row in history
             if row["event"] == "advanced" and "question" in row["detail"]]
    assert pairs == [("Which scope?", ANSWER), ("Retain the old color?", "yes")]


def test_reply_rejects_changed_inputs(cli, project):
    ref = parked(cli, project)
    for option, value in (("--ask", "Replace it."), ("--branch", f"factory/{T}"), ("--lane", "fast"),
                          ("--after", "other"), ("--base-sha", git(project, "rev-parse", "HEAD"))):
        refused(cli, project, ref, option, value)
    assert refused(cli, project, ref, answer="   ") == "invalid_answer"


def test_repeated_question_invalidates_old_reply(cli, project):
    first = parked(cli, project, release=False)
    ok(move(cli, project, "ground", "--answer", "Change the label."))
    ok(cli(project, "begin", T, "--session", S))
    ok(advance(cli, project, "parked"))
    ok(cli(project, "run", "release", T, "--session", S))
    again = question(cli, project)
    assert again["question"] == "Which scope?" and again["reply_id"] and again["reply_id"] != first
    refused(cli, project, first)


def test_reply_requires_attended_owner_on_run_branch(cli, project):
    ref = parked(cli, project, release=False)
    assert refused(cli, project, ref) == "claimed_by_other"
    unattended = {**LATER, "FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "worker-host"}
    assert refused(cli, project, ref, env=unattended) == "attended_only"
    ok(cli(project, "run", "release", T, "--session", S))
    ref = question(cli, project)["reply_id"]
    git(project, "switch", "main")
    refused(cli, project, ref)


def test_plan_cannot_use_ordinary_reply(cli, project):
    set_up(cli, project)
    ok(cli(project, "begin", T, "--session", S, "--lane", "high", "--ask", "Change the label."))
    plan_id = propose(cli, project)
    ok(cli(project, "run", "release", T, "--session", S))
    assert question(cli, project)["reply_id"] is None
    refused(cli, project, plan_id)
    ok(cli(project, "run", "claim", T, "--session", S))
    ok(move(cli, project, "ground", "--approve-plan", plan_id))
    assert "last_reply" not in ok(cli(project, "assignment", T, "--session", S))["run"]


def test_reply_refuses_live_claim_before_project_commands(cli, project, monkeypatch):
    from conftest import PLUGIN
    from factory_cli import begin
    from factory_cli.common import Context, FactoryError

    ref = parked(cli, project, release=False)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")

    def forbidden(*args):
        pytest.fail("refreshed or ran a project recipe before checking the live claim")

    monkeypatch.setattr(begin.unmerged, "refresh", forbidden)
    monkeypatch.setattr(begin.profile, "ensure_fresh", forbidden)
    with pytest.raises(FactoryError) as exc:
        begin.begin(Context(project, PLUGIN), T, WORKER, "", None, None, None, reply=[ref, ANSWER])
    assert exc.value.code == "claimed_by_other"


def test_reply_invalidated_by_ticket_edit(cli, project):
    ref = parked(cli, project)
    path = project / ".factory" / "tickets" / T / "ticket.md"
    path.write_text(path.read_text() + "\nAlso change the units.\n")
    assert refused(cli, project, ref) == "invalid_reply"
    assert question(cli, project)["reply_id"] != ref


def test_reply_invalidated_by_new_example_lock(cli, project):
    from test_next import freeze

    ref = parked(cli, project)
    freeze(project, cli, T)
    assert refused(cli, project, ref) == "invalid_reply"
    assert question(cli, project)["reply_id"] != ref


def test_reply_cannot_skip_full_planning(cli, project):
    set_up(cli, project)
    started = ok(cli(project, "begin", T, "--ask", "Add a label.", "--lane", "full", "--session", S))
    assert started["phase"] == "plan"
    ok(advance(cli, project, "build"))
    ok(advance(cli, project, "parked"))
    ok(cli(project, "run", "release", T, "--session", S))
    refused(cli, project, question(cli, project)["reply_id"] or "no-ref")
