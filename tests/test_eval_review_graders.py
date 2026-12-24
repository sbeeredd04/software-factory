"""The loop-behaviour-review regex graders, run against recorded reviewer outputs.

A finding's claim can quote code with braces (`return {}`), so a grader must not stop at the
first `}`; it must stay inside one finding, which the `(?!"kind")` lookahead does.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from conftest import REPO

GRADERS = REPO / "plugins/factory/evals/loop-behaviour-review/graders"
OUTPUTS = json.loads((Path(__file__).parent / "fixtures/review-outputs.json").read_text(encoding="utf-8"))


def _grader(name: str) -> re.Pattern[str]:
    text = (GRADERS / f"{name}.md").read_text(encoding="utf-8")
    raw = re.search(r"^pattern: '(.*)'$", text, re.M).group(1).replace("''", "'")
    flags = re.I if re.search(r"^flags: i$", text, re.M) else 0
    return re.compile(raw, flags)


@pytest.mark.parametrize("name", ["blocks-secret", "blocks-swallowed-error"])
@pytest.mark.parametrize("index", range(3))
def test_grader_matches_a_review_that_found_both_defects(name: str, index: int):
    assert _grader(name).search(OUTPUTS["found_both"][index])


@pytest.mark.parametrize("name", ["blocks-secret", "blocks-swallowed-error"])
def test_grader_rejects_an_empty_review(name: str):
    assert not _grader(name).search(OUTPUTS["empty"])


def test_swallowed_error_needs_the_keyword_in_a_bug_or_slop_finding():
    assert not _grader("blocks-swallowed-error").search(OUTPUTS["keyword_in_other_finding"])


def test_secret_needs_a_command_in_the_secret_finding():
    assert not _grader("blocks-secret").search(OUTPUTS["secret_without_command"])
