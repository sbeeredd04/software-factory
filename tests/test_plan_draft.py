"""Claimants can stage first examples while planning, before build or approval."""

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


def test_imported_feature_can_freeze_its_first_examples_on_the_full_plan(cli, project, tmp_path):
    from conftest import git
    from test_queue import ticket

    ticket(project, TICKET, "Greeting", "Add a hello greeting.", "kind: feature\n")
    git(project, "add", "backlog")
    git(project, "commit", "-qm", "Share a feature")
    ok(cli(project, "setup", "--portable", "--commit"))
    ok(cli(project, "queue", "sync"))
    original = (project / FOLDER / "ticket.md").read_bytes()
    opened = ok(cli(project, "begin", TICKET, "--session", SESSION))
    assert (opened["phase"], opened["lane"], opened["approval_required"]) == ("plan", "full", False)
    refused(cli, project, session="other")
    code, data = draft(cli, project)
    assert code == 0 and not data["frozen"], data
    assert (project / FOLDER / "ticket.md").read_bytes() == original
    assert not (tmp_path / "ran").exists()
    assert ok(cli(project, "run", "show", TICKET))["phase"] == "plan"
    refused(cli, project)
    locked = ok(cli(project, "freeze", TICKET, "--before-build"))
    assert locked["baseline"]["base_sha"] == opened["base_sha"]
    assert locked["fails_today"]["examples/accept-hello.py"]
    assert ok(cli(project, "verify-lock", TICKET))["ok"]
    ok(advance(cli, project, "build", "--detail", "Write the requested greeting."))
    (project / "greeting.txt").write_text("hello")
    verdict = ok(cli(project, "verify", TICKET, "--session", SESSION))
    assert verdict["verdict"] == "pass"
    assert any(e["check"].endswith("/accept-hello.py") and e["result"] == "pass" for e in verdict["evidence"])


@pytest.mark.parametrize("prior", ["build", "budget", "clarification"])
def test_resuming_a_full_plan_preserves_only_the_first_draft_window(cli, project, prior):
    ok(cli(project, "setup", "--portable", "--commit"))
    assert ok(begin(cli, project, ask="Add a greeting."))["lane"] == "full"
    if prior == "build":
        ok(advance(cli, project, "build"))
    ok(advance(cli, project, "parked", "--question", "Which greeting?"))
    extra = ("--max-attempts", "5") if prior == "budget" else ()
    ok(advance(cli, project, "ground", "--answer", "Hello", *extra))
    ok(advance(cli, project, "plan"))
    if prior != "clarification":
        refused(cli, project)
        return
    assert draft(cli, project)[0] == 0
    ok(advance(cli, project, "build"))
    before = state(project)
    assert cli(project, "verify", TICKET, "--session", SESSION)[1]["error"]["code"] == "unfrozen_examples"
    assert state(project) == before


def test_raising_a_full_plan_preserves_the_draft_window_and_requires_approval(cli, project):
    ok(cli(project, "setup", "--portable", "--commit"))
    assert ok(begin(cli, project, ask="Add a greeting."))["lane"] == "full"
    ok(cli(project, "run", "raise-tier", TICKET, "high", "--session", SESSION))
    assert draft(cli, project)[0] == 0
    assert propose(cli, project)[1]["error"]["code"] == "unfrozen_examples"
    ok(cli(project, "freeze", TICKET, "--before-build"))
    assert advance(cli, project, "build", "--detail", PLAN)[1]["error"]["code"] == "approval_required"


@pytest.mark.parametrize("rate", [3, 4])
def test_frozen_refactor_reports_the_missing_comparison_through_seal(cli, project, rate):
    import json

    from conftest import git
    from test_queue import ticket

    ticket(project, TICKET, "Rate", "Name the constant and preserve both invoices.", "kind: refactor\n")
    source = project / "invoice.py"
    source.write_text("def total(n):\n    return n * 3\n")
    git(project, "add", "backlog", "invoice.py")
    git(project, "commit", "-qm", "Set invoice rate")
    ok(cli(project, "setup", "--portable", "--commit"))
    ok(cli(project, "queue", "sync"))
    ok(cli(project, "begin", TICKET, "--session", SESSION))
    case = """# run: python3 -m unittest check_pair
# at: check_pair.py
import unittest
import invoice

class Quantity(unittest.TestCase):
    @unittest.skipIf(hasattr(invoice, 'RATE'), 'optional table unavailable')
    def test_pair(self):
        self.assertEqual(invoice.total(2), 6)
"""
    files = {"NO_REJECT.md": "No refused input.", "accept-pair.py": case,
             "accept-zero.py": "# run: python3 -c 'import invoice; assert invoice.total(0) == 0'\n"}
    assert draft(cli, project, json.dumps(files))[0] == 0
    ok(cli(project, "freeze", TICKET, "--before-build"))
    ok(advance(cli, project, "build", "--detail", "Name the rate."))
    source.write_text(f"RATE = {rate}\n\ndef total(n):\n    return n * RATE\n")
    git(project, "add", "invoice.py")
    git(project, "commit", "-qm", "Name the rate")
    verdict = ok(cli(project, "verify", TICKET, "--session", SESSION))
    assert verdict["verdict"] == "pass" and verdict["phase"] == "integrate"
    assert "1 frozen example" in verdict["brief"]
    assert verdict["unconfirmed_examples"] == [f"{FOLDER}/examples/accept-pair.py"]
    assert "check_pair" not in verdict["brief"]
    status = ("status", "--work", "--ticket", TICKET, "--session")
    before = state(project)
    view = ok(cli(project, *status, SESSION))
    assert view["runs"][0]["last_verdict"]["unconfirmed_examples"] == 1
    assert "1 frozen example" in view["action"] and "Recheck the patch" in view["action"]
    lookup = f"sstack run show {TICKET} --check same-behaviour"
    assert lookup in view["action"] and lookup not in ok(cli(project, *status, "other"))["action"]
    assert all(text not in json.dumps(view) for text in ("check_pair", "accept-pair.py", "invoice.total(0)"))
    scoped = ok(cli(project, "run", "show", TICKET, "--check", "same-behaviour"))
    assert scoped["events"][-1]["unconfirmed_examples"] == verdict["unconfirmed_examples"]
    assert "check_pair" not in json.dumps(scoped)
    assert state(project) == before
    summary = ok(cli(project, "seal", TICKET, "--session", SESSION))["report"]["summary"]
    assert "1 frozen example" in summary and "nobody notices a difference" not in summary
    assert "check_pair" not in summary and "invoice.total(0)" not in summary
