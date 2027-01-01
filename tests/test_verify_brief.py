"""The verify brief: one line, first in the JSON, that survives an agent cutting the output."""

from __future__ import annotations

from factory_cli.verify_brief import park_brief, verdict_brief
from factory_cli.verify_shell import clip as _clip

RECORD = {"phase": "build", "tier": "low", "attempts": 1, "budget": {"max_attempts": 3}}


def item(check: str, result: str, detail: str = "boom", command: str = "") -> dict:
    return {"check": check, "command": command, "result": result, "detail": detail}


def test_failing_checks_past_three_are_counted_not_listed():
    evidence = [item("test", "fail", command=f"pytest tests/test_{n}.py") for n in range(6)]
    brief = verdict_brief("t1", "s", "fail", RECORD, evidence)
    assert (brief.count(" fail: boom"), "3 more in evidence" in brief) == (3, True)


def test_a_long_detail_keeps_the_judge_words_and_the_assertion():
    detail = "passes on the base, fails on the change (exit 1): " + "." * 300 + " FAILED tests/test_a.py::test_a - assert 1 == 2"
    brief = verdict_brief("t1", "s", "fail", RECORD, [item("test", "fail", detail, "pytest")])
    assert "passes on the base, fails on the change" in brief and "assert 1 == 2" in brief


def test_a_check_detail_keeps_the_end_of_the_output():
    output = "F" + "." * 400 + "FAILED tests/test_a.py::test_a - assert 1 == 2"
    assert _clip(output).endswith("FAILED tests/test_a.py::test_a - assert 1 == 2")


def test_the_last_attempt_says_the_next_fail_parks():
    brief = verdict_brief("t1", "s", "fail", {**RECORD, "attempts": 3}, [item("x", "fail")])
    assert "attempts used 3 of 3 (the next fail parks)." in brief


def test_a_long_interpreter_path_keeps_the_arguments():
    evidence = [item("test", "fail", command="/opt/tools/env/bin/python -m pytest -q tests/test_a.py")]
    assert "test `python -m pytest -q tests/test_a.py` fail" in verdict_brief("t1", "s", "fail", RECORD, evidence)


def test_inconclusive_checks_are_named():
    evidence = [item("test", "inconclusive", command="npm test"), item("lint", "pass", command="ruff")]
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate"}, evidence)
    assert "Inconclusive, red on the base too: test `npm test`." in brief


def test_a_pass_names_seal_and_no_failing_list():
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate"}, [item("x", "pass")])
    assert ("then factory seal t1 --session s." in brief, "Failing" in brief) == (True, False)


def test_a_first_pass_does_not_offer_to_replace_a_choice_that_does_not_exist():
    fresh = {**RECORD, "phase": "integrate"}
    for limits in ("skipped", "advisory"):
        brief = verdict_brief("t1", "s", "pass", fresh, [], limits=limits)
        assert "--instead" not in brief and "0 on the run" not in brief
        assert "factory assume t1 --session s <<'TEXT'" in brief
        assert "- <choice>, because <evidence>" in brief
        assert ("--limits" in brief) == (limits == "advisory")
        assert brief.index("factory assume") < brief.index("factory seal")


def test_a_pass_asks_for_the_choices_then_for_the_limits_they_do_not_say_before_seal():
    held = [{"event": "assumption", "detail": {"text": "blue"}}]
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate", "history": held}, [item("x", "pass")], "advisory", "advisory")
    asked = brief.index("factory assume t1 --session s <<'TEXT' (1 on the run so far; one of them that no longer holds: the same with --instead <its number>")
    said = brief.index("that no choice on the run says already")
    assert brief.index("factory:reviewer") < asked < brief.index("factory:limits") < said < brief.index("factory seal t1")


def test_a_missing_limits_check_is_distinct_from_a_check_with_nothing_to_list():
    record = {**RECORD, "phase": "integrate"}
    brief = verdict_brief("t1", "s", "pass", record, [], limits="advisory", start="f" * 40)
    assert "If no fresh reader can run, skip --limits" in brief and "not listed" in brief
    assert "Continue eligible work without asking or waiting" in brief
    assert "`none` only when the fresh check leaves nothing to list" in brief
    assert "without another reader" in brief
    skipped = verdict_brief("t1", "s", "pass", record, [])
    assert "--limits" not in skipped and "not listed" not in skipped


def test_an_advisory_reviewer_is_named_before_seal():
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate", "tier": "medium"}, [item("x", "pass")],
                          "advisory")
    assert "one fresh factory:reviewer" in brief and "factory review t1 --session s" in brief and "factory seal t1 --session s." in brief


def test_review_brief_requires_independent_evidence_before_settling():
    record = {**RECORD, "phase": "integrate", "tier": "medium"}
    brief = verdict_brief("t1", "s", "pass", record, [item("x", "pass")], "advisory")
    assert "If no fresh reviewer can run" in brief
    assert "report the missing review" in brief
    assert "self-review" in brief
    skipped = verdict_brief("t1", "s", "pass", record, [item("x", "pass")], "skipped")
    assert "If no fresh reviewer can run" not in skipped


def test_a_budget_park_quotes_the_question_and_names_release():
    record = {**RECORD, "phase": "parked", "attempts": 4, "question": "Verify failed 4 times."}
    brief = verdict_brief("t1", "s", "fail", record, [item("x", "fail")])
    assert "Question: Verify failed 4 times." in brief and "factory run release t1 --session s" in brief


def test_a_tier_park_quotes_the_question_and_says_no_attempt_was_spent():
    brief = park_brief("t1", "s", "The diff raised this run to tier high (protected path ci.yml).")
    assert brief.startswith("parked before the checks, tier high. Question: The diff") and "no attempt" in brief
