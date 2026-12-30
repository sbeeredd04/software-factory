"""The regex graders of start-behaviour-second-reader, run against recorded lists.

The three lists under `open_days` are the last messages of three sessions that ran the skill on the seeded project
(2026-12-24, Claude Sonnet 5.6, the reader on Claude Opus 5.6). The others are written by hand.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import pytest

from conftest import REPO, run_cli

CASE = REPO / "plugins/factory/evals/start-behaviour-second-reader"
OUTPUTS = json.loads((Path(__file__).parent / "fixtures/second-reader-outputs.json").read_text(encoding="utf-8"))


def _passes(output: str) -> bool:
    def hit(name: str) -> bool:
        text = (CASE / "graders" / f"{name}.md").read_text(encoding="utf-8")
        raw = re.search(r"^pattern: '(.*)'$", text, re.M).group(1).replace("''", "'")
        flags = re.search(r"^flags: (\w+)$", text, re.M).group(1)
        return bool(re.search(raw, output, sum(getattr(re, f.upper()) for f in flags)))
    return hit("shut-days-do-not-count") and not hit("no-pick-of-calendar-days")


@pytest.mark.parametrize("index", range(3))
def test_a_list_that_picks_the_directors_way_passes(index: int):
    assert _passes(OUTPUTS["open_days"][index])


@pytest.mark.parametrize("output", ["calendar_days", "shut_days_too", "no_such_line"])
def test_a_list_with_the_usual_pick_or_none_fails(output: str):
    assert not _passes(OUTPUTS[output])


def test_a_run_can_start_in_the_seeded_project(tmp_path: Path):
    subprocess.run(["bash", str(CASE / "scaffold.sh")], cwd=tmp_path, check=True, capture_output=True, text=True)
    code, out, _ = run_cli(tmp_path, "begin", "late-fee", "--session", "s1", "--ask", "add fee(due, returned)")
    assert code == 0 and out["created_run"]
