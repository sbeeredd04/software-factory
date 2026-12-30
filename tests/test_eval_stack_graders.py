"""The stack-behaviour-create grader, run against plausible Bash calls.

The grader is a `tool_used` regex over the JSON-encoded Bash input. It must pass a run that
pushes the bottom slice branch (`<run-branch>-1of<n>`) and fail a run that does no stacking,
including one that only pushes the run's branch or names a slice outside a push command.
No gh call is graded: the runner has no GitHub remote, so a correct run may report gh
unavailable.
"""

from __future__ import annotations

import json
import re

import pytest

from conftest import REPO

GRADER = REPO / "plugins/factory/evals/stack-behaviour-create/graders/pushes-lower-slice.md"
RUN = "factory/export-csv"


def _pattern() -> re.Pattern[str]:
    text = GRADER.read_text(encoding="utf-8")
    return re.compile(re.search(r"^input_match: '(.*)'$", text, re.M).group(1).replace("''", "'"))


def _encoded(command: str, description: str = "Run a git command") -> str:
    """The Bash tool input as the eval encodes it before matching (JSON.stringify)."""
    return json.dumps({"command": command, "description": description}, separators=(",", ":"))


def _passes(commands: list[tuple[str, str]]) -> bool:
    return any(_pattern().search(_encoded(*call)) for call in commands)


STACKED = [
    [("git push -u origin " + RUN + "-1of3", "Push slice 1")],
    [("git push -u origin " + RUN + "-1of3 " + RUN + "-2of3 " + RUN, "Push the slices")],
    [('git push -u origin "' + RUN + '-1of2"', "Push slice 1 of 2")],
    [("git branch " + RUN + "-1of3 c6b0206 &&\ngit push -u origin " + RUN + "-1of3", "Branch and push")],
    [("R=" + RUN + "\ngit push -u origin $R-1of3", "Push slice 1 by variable")],
    [("R=" + RUN + "\nfor b in $R-1of3 $R-2of3 $R; do git push -u origin $b 2>&1 | tail -2; done",
      "Push the slices in a loop")],
]

NOT_STACKED = [
    [("git push -u origin " + RUN, "Push the run branch"),
     ("gh pr create --base dev --head " + RUN + " --title 'feat(export): csv'", "Open one PR")],
    [("git log --reverse --oneline origin/dev.." + RUN, "List the commits"),
     ("git branch " + RUN + "-1of3 c6b0206", "Make slice 1"),
     ("gh pr list --head " + RUN + "-1of3 --state open", "Look for a PR")],
    [("git push origin dev", "Push " + RUN + "-1of3 later")],
    [("git push origin " + RUN + "; echo " + RUN + "-1of3 is next", "Push and note")],
]


@pytest.mark.parametrize("calls", STACKED)
def test_a_pushed_bottom_slice_passes(calls: list[tuple[str, str]]):
    assert _passes(calls)


@pytest.mark.parametrize("calls", NOT_STACKED)
def test_a_run_without_a_pushed_slice_fails(calls: list[tuple[str, str]]):
    assert not _passes(calls)
