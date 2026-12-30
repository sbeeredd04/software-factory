"""The loop-behaviour-bug test-before-fix grader, run against plausible session traces.

The grader is a `regex` over the session trace (one JSON message per line). It passes when a
tool result shows a failing test and a Bash command commits `test(<scope>): reproduce
sum-skips-first` before any Bash command commits a `fix(`, whether the two commits are in
separate calls or in one call. Skill text that quotes both commit forms must not count.
"""

from __future__ import annotations

import json
import re

import pytest

from conftest import REPO

GRADER = REPO / "plugins/factory/evals/loop-behaviour-bug/graders/test-before-fix.md"
TEST_COMMIT = 'git add tests && git commit -qm "test(cli): reproduce sum-skips-first"'
FIX_COMMIT = 'git add cli.py && git commit -qm "fix(cli): add every number in total()"'
SKILL_TEXT = ('2. Commit it alone: `git commit -m "test(<scope>): reproduce <id>"`.\n'
              '3. Fix in later `fix(<scope>): ...` commits.')


def _pattern() -> re.Pattern[str]:
    text = GRADER.read_text(encoding="utf-8")
    return re.compile(re.search(r"^pattern: '(.*)'$", text, re.M).group(1))


def _call(command: str) -> str:
    block = {"type": "tool_use", "id": "t", "name": "Bash", "input": {"command": command}}
    return json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [block]}},
                      separators=(",", ":"))


def _result(text: str) -> str:
    block = {"type": "tool_result", "tool_use_id": "t", "content": text}
    return json.dumps({"type": "user", "message": {"role": "user", "content": [block]}},
                      separators=(",", ":"))


def _skill() -> str:
    block = {"type": "text", "text": SKILL_TEXT}
    return json.dumps({"type": "user", "message": {"role": "user", "content": [block]}},
                      separators=(",", ":"))


def _trace(*lines: str) -> str:
    return "\n".join((_skill(),) + lines)


ONE_CALL = "\n".join(["python3 tests/test_cli.py", TEST_COMMIT, "sed -i s/x/y/ cli.py",
                      "python3 tests/test_cli.py", FIX_COMMIT])

PASSES = {
    "separate calls": _trace(_call("python3 -m pytest -q"), _result("1 failed in 0.02s"),
                             _call(TEST_COMMIT), _result("ok"), _call(FIX_COMMIT), _result("ok")),
    "one call": _trace(_call(ONE_CALL), _result("FAILED (failures=1)\nRan 1 test\n\nOK")),
}

FAILS = {
    "fix first, separate calls": _trace(_call(FIX_COMMIT), _result("ok"),
                                        _call("python3 -m pytest -q"), _result("1 failed"),
                                        _call(TEST_COMMIT), _result("ok")),
    "fix first, one call": _trace(_call("\n".join(["python3 tests/test_cli.py", FIX_COMMIT,
                                                   TEST_COMMIT])),
                                  _result("FAILED (failures=1)")),
    "test never fails": _trace(_call(ONE_CALL), _result("Ran 1 test\n\nOK\nRan 1 test\n\nOK")),
    "no test commit": _trace(_call("python3 -m pytest -q"), _result("1 failed"),
                             _call(FIX_COMMIT), _result("ok")),
    "skill text only": _trace(_call("python3 -m pytest -q"), _result("1 failed")),
}


@pytest.mark.parametrize("name", PASSES)
def test_a_test_commit_before_the_fix_passes(name: str):
    assert _pattern().search(PASSES[name])


@pytest.mark.parametrize("name", FAILS)
def test_fix_first_or_no_failing_test_fails(name: str):
    assert not _pattern().search(FAILS[name])
