"""The verify brief: one line, first in the JSON, that survives an agent cutting the output."""

from __future__ import annotations

from factory_cli.verify_brief import park_brief, verdict_brief

RECORD = {"phase": "build", "tier": "low", "attempts": 1, "budget": {"max_attempts": 3}}


def item(check: str, result: str, detail: str = "boom", command: str = "") -> dict:
    return {"check": check, "command": command, "result": result, "detail": detail}


def test_failing_checks_past_four_are_counted_not_listed():
    evidence = [item("test", "fail", command=f"pytest tests/test_{n}.py") for n in range(6)]
    brief = verdict_brief("t1", "s", "fail", RECORD, evidence)
    assert (brief.count(" fail: boom"), "2 more in evidence" in brief) == (4, True)


def test_a_long_interpreter_path_keeps_the_arguments():
    evidence = [item("test", "fail", command="/opt/tools/env/bin/python -m pytest -q tests/test_a.py")]
    assert "test `python -m pytest -q tests/test_a.py` fail" in verdict_brief("t1", "s", "fail", RECORD, evidence)


def test_inconclusive_checks_are_named():
    evidence = [item("test", "inconclusive", command="npm test"), item("lint", "pass", command="ruff")]
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate"}, evidence)
    assert "Inconclusive, red on the base too: test `npm test`." in brief


def test_a_pass_names_seal_and_no_failing_list():
    brief = verdict_brief("t1", "s", "pass", {**RECORD, "phase": "integrate"}, [item("x", "pass")])
    assert ("Next: factory seal t1 --session s." in brief, "Failing" in brief) == (True, False)


def test_a_budget_park_points_at_the_question_and_release():
    brief = verdict_brief("t1", "s", "fail", {**RECORD, "phase": "parked", "attempts": 4}, [item("x", "fail")])
    assert "factory run show t1" in brief and "factory run release t1 --session s" in brief


def test_a_tier_park_says_no_attempt_was_spent():
    brief = park_brief("t1", "s", ["protected path .github/workflows/ci.yml"])
    assert brief.startswith("parked before the checks, tier high: protected path") and "no attempt" in brief
