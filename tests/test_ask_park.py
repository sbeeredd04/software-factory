"""An unattended ask must park its run (live test, kill seeds 2 and 4).

After land was denied, the session ran factory ask, which only rendered five lines, and ended
the turn; the run stayed in integrate with no question, so nothing reached the director. Now
factory ask --ticket --session parks the run with the five lines as its question, and an
unattended ask that parks nothing is refused.
"""

from __future__ import annotations

import pytest

from factory_cli import ask

T = "t1"
UNATTENDED = {"FACTORY_UNATTENDED": "1", "CLAUDE_CODE_SESSION_ID": "host-a"}
ARGS = ("--action", "land t1 through a pull request", "--cost", "none", "--risk", "a revert undoes it",
        "--default", "t1 stays parked", "--yes-no", "land t1 now?")


def claimed_in_intake(cli, project) -> None:
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "abc123")
    assert code == 0, data
    code, data, _ = cli(project, "run", "claim", T, "--session", "s1", env=UNATTENDED)
    assert code == 0, data
    code, data, _ = cli(project, "run", "advance", T, "intake", "--session", "s1", env=UNATTENDED)
    assert code == 0, data


def test_ask_with_a_ticket_parks_the_run_with_the_five_lines(cli, project):
    claimed_in_intake(cli, project)
    code, data, _ = cli(project, "ask", *ARGS, "--ticket", T, "--session", "s1", env=UNATTENDED)
    assert code == 0 and data["parked"] is True, data
    _, record, _ = cli(project, "run", "show", T)
    assert record["phase"] == "parked" and record["question"] == data["text"] and ask.valid(record["question"])


def test_an_unattended_ask_that_parks_nothing_is_refused(cli, project):
    claimed_in_intake(cli, project)
    code, data, _ = cli(project, "ask", *ARGS, env=UNATTENDED)
    assert (code, data["error"]["code"]) == (1, "ask_not_recorded"), data


def test_an_ask_with_a_ticket_needs_the_claiming_session(cli, project):
    claimed_in_intake(cli, project)
    code, data, _ = cli(project, "ask", *ARGS, "--ticket", T, "--session", "s1", env={**UNATTENDED, "CLAUDE_CODE_SESSION_ID": "host-b"})
    assert (code, data["error"]["code"]) == (1, "claimed_by_other"), data


def parked(cli, project) -> str:
    """The question of a run that an unattended session parked."""
    claimed_in_intake(cli, project)
    code, data, _ = cli(project, "ask", *ARGS, "--ticket", T, "--session", "s1", env=UNATTENDED)
    assert code == 0, data
    return data["text"]


@pytest.mark.parametrize("phase", ["ground", "closed"])
def test_an_unattended_session_moves_no_run_out_of_parked(cli, project, phase):
    """With no --answer the move went through: it erased the question, and a run over its budget had no end."""
    question = parked(cli, project)
    code, data, _ = cli(project, "run", "advance", T, phase, "--session", "s1", env=UNATTENDED)
    assert (code, data["error"]["code"]) == (1, "attended_only"), data
    _, record, _ = cli(project, "run", "show", T)
    assert (record["phase"], record["question"]) == ("parked", question)


def test_the_director_answers_a_run_that_an_unattended_session_parked(cli, project):
    parked(cli, project)
    assert cli(project, "run", "release", T, "--session", "s1", env=UNATTENDED)[0] == 0
    person = {"CLAUDE_CODE_SESSION_ID": "host-b"}
    assert cli(project, "run", "claim", T, "--session", "s2", env=person)[0] == 0
    code, data, _ = cli(project, "run", "advance", T, "ground", "--session", "s2", "--answer", "yes", env=person)
    assert (code, data["phase"]) == (0, "ground"), data
