"""Only an attended decision on the current high-tier plan can open the build gate."""

import json

import pytest

from test_ask_park import UNATTENDED
from test_first_run import set_up
from test_runs import S, T, advance, record_file, start
from test_runs_gates import freeze, ok, raise_high

PLAN = "Round new orders to full packs"
QUESTION = "Approve the warehouse adjustment?"
ASK = ("--action", PLAN, "--cost", "none", "--risk", "revert the edit",
       "--default", "keep waiting", "--yes-no", QUESTION)


def high_plan(cli, project):
    start(cli, project)
    raise_high(cli, project)
    ok(advance(cli, project, "plan"))


def move(cli, project, phase, *args, session=S, env=None):
    return cli(project, "run", "advance", T, phase, "--session", session, *args, env=env)


def refused(cli, project, phase, *args, **kwargs):
    before = record_file(project).read_bytes()
    code, data, _ = move(cli, project, phase, *args, **kwargs)
    assert code != 0, data
    assert record_file(project).read_bytes() == before
    if phase == "build":
        assert data["error"]["code"] == "approval_required", data


def propose(cli, project):
    parked = ok(move(cli, project, "parked", "--question", QUESTION, "--plan", PLAN))
    request = parked["plan_request"]
    assert request["plan"] == PLAN and request["id"]
    return request["id"]


def test_unrelated_answer_after_raise_is_never_approval(cli, project):
    high_plan(cli, project)
    ok(advance(cli, project, "parked"))  # Which scope?
    reply = ok(move(cli, project, "ground", "--answer", "Approved as planned"))
    assert reply["history"][-1]["detail"]["answer"] == "Approved as planned"
    ok(advance(cli, project, "plan"))
    refused(cli, project, "build", "--detail", PLAN)


@pytest.mark.parametrize("resume", [("--answer", "no"), ("--answer", "Approved"), ("--max-attempts", "7")])
def test_a_reply_or_new_budget_resumes_without_approving(cli, project, resume):
    high_plan(cli, project)
    propose(cli, project)
    resumed = ok(move(cli, project, "ground", *resume))
    if resume[0] == "--max-attempts":
        assert resumed["budget"]["max_attempts"] == 7
    ok(advance(cli, project, "plan"))
    refused(cli, project, "build", "--detail", PLAN)


def test_plan_requests_need_high_tier_and_a_plan_or_build_park(cli, project):
    start(cli, project)
    ok(advance(cli, project, "intake"))
    refused(cli, project, "parked", "--question", QUESTION, "--plan", PLAN)
    ok(advance(cli, project, "parked"))
    ok(advance(cli, project, "ground"))
    ok(advance(cli, project, "plan"))
    refused(cli, project, "parked", "--question", QUESTION, "--plan", PLAN)
    raise_high(cli, project)
    refused(cli, project, "parked", "--question", QUESTION, "--plan", "  ")
    refused(cli, project, "parked", "--question", QUESTION, "--approve-plan", "unknown")


def test_approval_is_an_attended_resume_on_its_own(cli, project):
    high_plan(cli, project)
    approval = ("--approve-plan", propose(cli, project))
    refused(cli, project, "ground", *approval, "--answer", "no")
    refused(cli, project, "ground", *approval, "--max-attempts", "5")
    refused(cli, project, "closed", *approval)
    refused(cli, project, "ground", *approval, env=UNATTENDED)
    ok(move(cli, project, "ground", *approval))
    refused(cli, project, "plan", *approval)


def test_same_plan_asked_twice_has_separate_decisions(cli, project):
    high_plan(cli, project)
    first = propose(cli, project)
    ok(move(cli, project, "ground", "--approve-plan", first))
    ok(advance(cli, project, "plan"))
    second = propose(cli, project)
    assert second != first
    refused(cli, project, "ground", "--approve-plan", first)
    ok(move(cli, project, "ground", "--answer", "no"))
    ok(advance(cli, project, "plan"))
    refused(cli, project, "build", "--detail", PLAN)


def test_a_generic_park_cannot_reuse_prior_approval(cli, project):
    high_plan(cli, project)
    request = propose(cli, project)
    ok(move(cli, project, "ground", "--approve-plan", request))
    ok(advance(cli, project, "plan"))
    parked = ok(advance(cli, project, "parked"))
    assert not parked.get("plan_request")
    assert not parked.get("approved_plan")
    history = [e["detail"] for e in parked["history"] if e["event"] == "advanced"]
    assert any(row.get("requested_plan", {}).get("plan") == PLAN for row in history)
    refused(cli, project, "ground", "--approve-plan", request)
    ok(advance(cli, project, "ground"))
    ok(advance(cli, project, "plan"))
    refused(cli, project, "build", "--detail", PLAN)


@pytest.mark.parametrize("when", ["before approval", "after approval"])
def test_corrected_intent_invalidates_the_plan(cli, project, when):
    high_plan(cli, project)
    request = propose(cli, project)
    if when == "after approval":
        ok(move(cli, project, "ground", "--approve-plan", request))
    ok(cli(project, "intent", "append", "--type", "decision", "--source", "developer",
           "--text", "Keep fractional packs for new orders"))
    if when == "before approval":
        refused(cli, project, "ground", "--approve-plan", request)
        ok(advance(cli, project, "ground"))
    ok(advance(cli, project, "plan"))
    refused(cli, project, "build", "--detail", PLAN)


def test_ask_survives_handoff_and_only_the_approved_plan_builds(cli, project):
    set_up(cli, project)
    begin = ("begin", T, "--session", S, "--lane", "high")
    assert ok(cli(project, *begin, "--ask", "Adjust pack quantities"))["approval_required"]
    asked = ok(cli(project, "ask", "--ticket", T, "--session", S, "--plan", *ASK))
    request = asked["plan_request"]
    assert request["plan"] == PLAN and PLAN in asked["text"]
    ok(cli(project, "run", "release", T, "--session", S))
    ok(cli(project, "run", "claim", T, "--session", "relief"))
    shown = ok(cli(project, "run", "show", T))
    assert shown["plan_request"] == request and shown["question"] == asked["text"]
    code, view, raw = cli(project, "status", "--work", "--ticket", T, "--session", "relief")
    assert code == 0 and view["runs"][0]["question_pending"]
    assert PLAN not in raw and QUESTION not in raw
    ok(move(cli, project, "ground", "--approve-plan", request["id"], session="relief"))
    ok(cli(project, "run", "release", T, "--session", "relief"))
    resumed = ok(cli(project, *begin))
    assert resumed["phase"] == "plan" and not resumed["approval_required"]
    raise_high(cli, project)  # A second high reading does not change the plan.
    refused(cli, project, "build")
    refused(cli, project, "build", "--detail", PLAN + " and amend existing orders")
    assert ok(move(cli, project, "build", "--detail", PLAN))["phase"] == "build"


@pytest.mark.parametrize("decision", ["answer", "approve"])
def test_frozen_examples_stay_locked_after_a_decision(cli, project, decision):
    high_plan(cli, project)
    freeze(cli, project)
    if decision == "approve":
        request = propose(cli, project)
        ok(move(cli, project, "ground", "--approve-plan", request))
    else:
        ok(advance(cli, project, "parked"))
        ok(move(cli, project, "ground", "--answer", "New orders only"))
    code, data, _ = cli(project, "freeze", T, "--undo")
    assert code == 1 and data["error"]["code"] == "already_frozen", data
    assert ok(cli(project, "verify-lock", T))["ok"]


@pytest.mark.parametrize("revise", [True, False])
def test_keep_progress_but_revisit_a_revised_assignment(cli, project, revise):
    set_up(cli, project)
    ok(cli(project, "begin", T, "--session", S, "--ask", PLAN, "--lane", "high"))
    args = ("assignment", T, "--record", "--session", S)
    brief = {"objective": PLAN, "criteria": ["Check pack count"], "protected": [],
             "remaining": ["Test"], "next": "Test"}
    ok(cli(project, *args, stdin=json.dumps(brief)))
    request = propose(cli, project)
    ok(move(cli, project, "ground", "--approve-plan", request))
    ok(advance(cli, project, "plan"))
    ok(cli(project, *args, stdin=json.dumps(brief)))
    handoff = ok(cli(project, "assignment", T, "--export", "--session", S))
    folder = project / "sstack-handoffs"
    folder.mkdir(exist_ok=True)
    (folder / f"{T}.json").write_text(json.dumps(handoff))
    if revise:
        brief["objective"] = "Keep fractional quantities"
        ok(cli(project, *args, "--revise", stdin=json.dumps(brief)))
        refused(cli, project, "build", "--detail", PLAN)
    else:
        brief.update(remaining=[], completed=["Test"], next="Review", constraints=[], decisions=[])
        ok(cli(project, *args, stdin=json.dumps(brief)))
        assert ok(move(cli, project, "build", "--detail", PLAN))["phase"] == "build"


def test_resume_parked_plan_after_work_on_another_branch(cli, project):
    from conftest import git

    set_up(cli, project)
    begin = ("begin", T, "--session", S)
    branch = ok(cli(project, *begin, "--ask", PLAN, "--lane", "high"))["branch"]
    request = propose(cli, project)
    ok(cli(project, "run", "release", T, "--session", S))
    git(project, "switch", "main")
    ok(cli(project, "run", "claim", T, "--session", S))
    refused(cli, project, "ground", "--approve-plan", request)
    assert ok(cli(project, *begin))["phase"] == "parked"
    assert git(project, "branch", "--show-current") == branch
    assert ok(cli(project, "run", "show", T))["plan_request"]["id"] == request
    ok(move(cli, project, "ground", "--approve-plan", request))
    ok(advance(cli, project, "plan"))
    assert ok(move(cli, project, "build", "--detail", PLAN))["phase"] == "build"
