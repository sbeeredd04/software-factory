"""A high-lane claimant can stage examples before asking for a plan decision."""

import pytest

from test_lean import SESSION, TICKET, begin, setup_committed
from test_plan_approval import ASK, PLAN
from test_runs_gates import ok
from test_ticket_draft import FILES, FOLDER, draft, refused, state


@pytest.fixture
def planning(cli, project):
    setup_committed(cli, project)
    opened = ok(begin(cli, project, "--lane", "high", ask=PLAN))
    assert opened["phase"] == "plan" and opened["approval_required"]
    return project


def advance(cli, project, phase, *args):
    return cli(project, "run", "advance", TICKET, phase, "--session", SESSION, *args)


def propose(cli, project):
    return cli(project, "ask", "--ticket", TICKET, "--session", SESSION, "--plan", *ASK)


@pytest.mark.parametrize("clarify", [False, True])
def test_plan_draft_needs_freeze_then_explicit_approval(cli, planning, tmp_path, clarify):
    if clarify:
        ok(advance(cli, planning, "parked", "--question", "Which orders?"))
        ok(advance(cli, planning, "ground", "--answer", "New orders only"))
        ok(advance(cli, planning, "plan"))

    code, data = draft(cli, planning)
    assert code == 0 and data["frozen"] is False, data
    folder = planning / FOLDER
    assert {p.name: p.read_text() for p in (folder / "examples").iterdir()} == FILES
    assert not (folder / "examples.lock").exists()
    run = ok(cli(planning, "run", "show", TICKET))
    assert (run["phase"], run["tier"], run["attempts"]) == ("plan", "high", 0)
    assert not run.get("approved_plan") and not run.get("plan_request")

    before = state(planning)
    code, data, _ = propose(cli, planning)
    assert code == 1 and data["error"]["code"] == "unfrozen_examples", data
    assert state(planning) == before and not (tmp_path / "ran").exists()
    frozen = ok(cli(planning, "freeze", TICKET, "--before-build"))
    assert frozen["fails_today"]["examples/accept-hello.py"] and (tmp_path / "ran").exists()
    code, data, _ = advance(cli, planning, "build", "--detail", PLAN)
    assert code == 1 and data["error"]["code"] == "approval_required", data
    request = ok(propose(cli, planning))["plan_request"]
    ok(advance(cli, planning, "ground", "--approve-plan", request["id"]))
    ok(advance(cli, planning, "plan"))
    assert ok(advance(cli, planning, "build", "--detail", PLAN))["phase"] == "build"


@pytest.mark.parametrize("decision", ["withdraw", "approve", "budget"])
def test_a_plan_decision_or_new_budget_ends_the_draft_window(cli, planning, decision):
    if decision == "budget":
        ok(advance(cli, planning, "parked", "--question", "More attempts?"))
        ok(advance(cli, planning, "ground", "--max-attempts", "7"))
    else:
        request = ok(propose(cli, planning))["plan_request"]
        refused(cli, planning)
        reply = ("--approve-plan", request["id"]) if decision == "approve" else ("--answer", "No")
        ok(advance(cli, planning, "ground", *reply))
    ok(advance(cli, planning, "plan"))
    refused(cli, planning)


def test_plan_draft_requires_the_claimant_and_clean_base(cli, planning):
    refused(cli, planning, session="other")
    path = planning / "README.md"
    path.write_text("pending\n")
    refused(cli, planning)
    assert path.read_text() == "pending\n"


def test_legacy_intake_files_are_not_a_submitted_plan_draft(cli, planning):
    from test_lean import DISCRIMINATING, example

    example(planning, DISCRIMINATING)
    assert ok(propose(cli, planning))["plan_request"]["plan"] == PLAN


def test_plan_request_needs_the_actual_frozen_draft(cli, planning, tmp_path):
    assert draft(cli, planning)[0] == 0
    ok(cli(planning, "freeze", TICKET, "--before-build"))
    lock = planning / FOLDER / "examples.lock"
    saved = tmp_path / "saved-lock"
    lock.rename(saved)
    assert propose(cli, planning)[1]["error"]["code"] == "ticket_missing"
    saved.rename(lock)
    ok(cli(planning, "freeze", TICKET, "--undo"))
    assert propose(cli, planning)[1]["error"]["code"] == "unfrozen_examples"
