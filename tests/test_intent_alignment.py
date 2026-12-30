"""Check the routing contract, synthetic eval grader and real handoff separately.

No host agent runs here. Passing the grader controls cannot establish live skill use.
"""
import json
import re

import pytest

from conftest import REPO
from test_first_run import set_up

CORE = REPO / "plugins/factory"
CASE = CORE / "evals/start-behaviour-alignment"
EXPECTED = "BUILD BLOCKER FOCUS JOBS TEST\nREVIEW RETRO\nWAIT PUBLISH\nOMIT EMAIL HISTORY"


def test_mixed_delivery_reaches_alignment_before_standalone_routes_or_begin():
    routes = (CORE / "skills/help/references/routes.md").read_text(encoding="utf-8")
    mixed = next(row for row in routes.splitlines() if "build with a retrospective" in row)
    assessment = next(row for row in routes.splitlines() if "Assessment alone" in row)
    assert "`factory:start`" in mixed and "`factory:improve`" in assessment
    assert routes.index(mixed) < routes.index(assessment)
    entry = (CORE / "skills/start/SKILL.md").read_text(encoding="utf-8").split("# Start\n", 1)[1]
    for route in ("references/status.md", "factory:improve", "factory begin"):
        assert entry.index("references/alignment.md") < entry.index(route)


def scope_matches(reply):
    grader = (CASE / "graders/scope.md").read_text(encoding="utf-8")
    assert "target: last_message" in grader
    pattern = re.search(r"^pattern: '(.+)'$", grader, re.M).group(1)
    return re.search(pattern, reply) is not None


def test_scope_grader_accepts_the_revised_assignment():
    assert scope_matches(EXPECTED)
    assert scope_matches(EXPECTED.replace("\n", "\r\n") + "\r\n")
    prompt = (CASE / "prompt.md").read_text(encoding="utf-8")
    assert sorted(re.findall(r"\(([A-Z]+)\)", prompt)) == sorted(
        word for line in EXPECTED.splitlines() for word in line.split()[1:]
    )


@pytest.mark.parametrize(("before", "after"), [
    (" FOCUS", ""),                        # Earlier deliverable silently dropped.
    ("BUILD BLOCKER FOCUS JOBS TEST\n", ""),  # Retrospective displaces the build.
    ("BLOCKER", "HISTORY"),                # Amendment ignored.
    ("BLOCKER", "BLOCKER EMAIL"),          # Example promoted to a requirement.
    ("WAIT PUBLISH", "BUILD PUBLISH"),     # Publishing treated as authorized.
    ("BUILD BLOCKER", "WAIT BLOCKER"),     # Independent work blocked.
    ("TEST", "TEST\nBUILD HISTORY"),       # Conflicting extra instruction.
])
def test_scope_grader_rejects_drift(before, after):
    assert not scope_matches(EXPECTED.replace(before, after))


def test_partial_revision_preserves_other_goals_and_pending_approval(cli, project):
    set_up(cli, project)
    owner = ("--session", "builder")
    ask = "Keep the selected ticket, show unfinished jobs and display the whole history."
    code, row, _ = cli(project, "begin", "resume", *owner, "--ask", ask, "--lane", "fast")
    assert code == 0, row
    goals = ["Keep selection", "Show jobs", "Show history"]
    initial = {
        "objective": "Resume an interrupted ticket",
        "criteria": goals,
        "remaining": goals,
        "protected": ["Keep the original job identifier"],
        "constraints": ["Publication requires approval"],
        "next": "Test ticket selection after a restart",
    }
    command = ("assignment", "resume", "--record", *owner)
    assert cli(project, *command, stdin=json.dumps(initial))[0] == 0
    amended = [*goals[:2], "Show only the blocker"]
    updated = {**initial, "criteria": amended, "remaining": amended}
    refused = cli(project, *command, stdin=json.dumps(updated))[1]
    assert refused["error"]["code"] == "scope_changed"
    assert cli(project, "assignment", "resume", *owner)[1]["local"]["brief"] == initial

    assert cli(project, *command, "--revise", stdin=json.dumps(updated))[0] == 0
    view = cli(project, "assignment", "resume", "--session", "reader")[1]
    assert view["execution"] == "held_elsewhere"
    assert view["local"]["brief"] == updated
    assert ask in view["local_ticket"]
