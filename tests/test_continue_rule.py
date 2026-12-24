"""ARCHITECTURE.md AD-16: the loop and start skills continue to the next ticket instead of stopping."""

from __future__ import annotations

import re

import pytest

from conftest import PLUGIN


@pytest.mark.parametrize("skill", ["loop", "start"])
def test_a_skill_ends_each_ticket_by_asking_factory_next(skill: str):
    text = (PLUGIN / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    step = re.search(r"\*\*(?:\d+\. )?Continue\.\*\*(.*?)(?:\n\d+\. \*\*|\n## |\Z)", text, re.S)
    assert step, f"{skill} has no Continue step"
    assert "factory next --session" in step.group(1) and "ticket: null" in step.group(1)


def test_seal_done_no_longer_tells_the_loop_to_stop():
    report = (PLUGIN / "skills" / "loop" / "references" / "report.md").read_text(encoding="utf-8")
    assert "do not integrate, push, or run `factory next`" not in report
    assert "loop step 6, Continue" in report.split("## 1.")[0]
