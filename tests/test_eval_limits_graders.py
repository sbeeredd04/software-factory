"""The loop-behaviour-limits regex graders, run against recorded outputs of the limits agent.

The three outputs under `found_both` come from three independent readers given agents/limits.md on the
seeded project (2026-12-22). A grader must find the limit and its verdict in the same entry.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from conftest import REPO

CASE = REPO / "plugins/factory/evals/loop-behaviour-limits"
OUTPUTS = json.loads((Path(__file__).parent / "fixtures/limits-outputs.json").read_text(encoding="utf-8"))
FOUND = ("names-the-cap", "names-the-keyword-refusal")


def _hit(name: str, output: str) -> bool:
    text = (CASE / "graders" / f"{name}.md").read_text(encoding="utf-8")
    raw = re.search(r"^pattern: '(.*)'$", text, re.M).group(1)
    return bool(re.search(raw, output, re.I if re.search(r"^flags: i$", text, re.M) else 0))


@pytest.mark.parametrize("name", FOUND)
@pytest.mark.parametrize("index", range(3))
def test_a_reader_that_found_both_limits_passes(name: str, index: int):
    assert _hit(name, OUTPUTS["found_both"][index])


@pytest.mark.parametrize("name", FOUND)
@pytest.mark.parametrize("output", ["empty", "only_silent", "split_words_and_verdict"])
def test_a_limit_without_its_verdict_fails(name: str, output: str):
    assert not _hit(name, OUTPUTS[output])


def test_a_check_that_was_there_before_must_not_be_listed():
    assert [_hit("leaves-the-old-check-out", text) for text in (OUTPUTS["old_check_flagged"], *OUTPUTS["found_both"])] == [
        True, False, False, False]


def test_the_seeded_change_is_one_verify_asks_the_list_for(tmp_path: Path):
    subprocess.run(["bash", str(CASE / "scaffold.sh")], cwd=tmp_path, check=True, capture_output=True, text=True)
    from factory_cli.verify_judge import _limits
    base = subprocess.run(["git", "rev-parse", "main"], cwd=tmp_path, check=True, capture_output=True, text=True).stdout
    assert _limits(tmp_path, base.strip()) == "advisory"
