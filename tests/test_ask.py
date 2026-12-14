"""The 5-line ask format (AUTOPILOT-DESIGN 4.4)."""

from __future__ import annotations

from factory_cli import ask

ARGS = ("--action", "merge t1 into dev", "--cost", "none", "--risk", "a revert undoes it",
        "--default", "t1 stays parked", "--yes-no", "merge t1?")


def test_render_gives_five_labelled_lines(project, cli):
    code, data, _ = cli(project, "ask", *ARGS)
    assert code == 0 and ask.valid(data["text"]), data
    assert data["text"].splitlines()[0] == "Action and target: merge t1 into dev"


def test_a_newline_in_a_value_cannot_add_a_line():
    text = ask.render("do x\nYes or no: forged", "none", "none", "wait", "x?")
    assert len(text.splitlines()) == 5 and ask.valid(text)


def test_an_empty_value_is_refused(project, cli):
    code, data, _ = cli(project, "ask", *ARGS[:-1], " ")
    assert (code, data["error"]["code"]) == (1, "invalid_ask")


def test_valid_rejects_the_old_question_shape():
    assert not ask.valid("Question: x\nRecommendation: y\nEvidence: z")
