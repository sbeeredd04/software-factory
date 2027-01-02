"""ARCHITECTURE.md AD-6: the second reader gets every pick, and any entry that speaks for a pick counts as evidence."""

from __future__ import annotations

import re

from conftest import PLUGIN


def _step_two() -> str:
    text = (PLUGIN / "skills" / "start" / "SKILL.md").read_text(encoding="utf-8")
    step = re.search(r"\n\*\*2\. (.*?)\n\*\*3\. ", text, re.S)
    assert step, "start has no step 2"
    return " ".join(step.group(1).split())


def test_every_pick_goes_to_the_second_reader_marked_as_a_guess():
    """Beside a long record the agent finds an entry for nearly every pick, so its own marks would keep them back (H86)."""
    hand = next(s for s in _step_two().split("- ") if "`factory:stand-in`" in s)
    assert "`(guess)` behind every pick, also one that names entries" in hand


def test_later_choices_go_to_a_fresh_reader_before_the_first_verify():
    """Of 140 choices made after the list a person would have struck 51, and 22 after this look (H96)."""
    later = next(s for s in _step_two().split("- ") if s.startswith("A choice that comes up later"))
    assert "Before the first `factory verify`" in later and "one fresh `factory:stand-in` in the same way" in later


def test_any_entry_that_speaks_for_a_pick_is_evidence():
    """Asked for an entry that settles the very point, the agent stops using the record and picks worse (H87)."""
    assert "the entries that make you expect it (I12) or the word guess" in _step_two()


def test_a_list_opens_with_what_weighs_most():
    """Guesses in front moved what a director took back out of the first three lines (H89)."""
    assert "what weighs most comes first" in _step_two() and "guesses come first" not in _step_two()


def test_the_reader_is_a_fresh_agent_on_the_model_it_was_measured_with():
    head = (PLUGIN / "agents" / "stand-in.md").read_text(encoding="utf-8").split("---")[1]
    assert "\nmodel: opus\n" in head and "\neffort: high\n" in head


def test_open_choices_are_reviewed_without_a_blanket_wait():
    from factory_cli.project import SAY_BACK

    assert "numbered, and wait" not in SAY_BACK
    assert "reversible details" in SAY_BACK and "delegated choices" in SAY_BACK
    assert "required approvals" in SAY_BACK and "dependent work" in SAY_BACK
