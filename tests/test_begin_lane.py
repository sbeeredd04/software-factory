"""begin.infer_lane: a bare ask that adds a feature takes the full lane; a fix stays fast."""

from __future__ import annotations

import pytest

from factory_cli.begin import infer_lane


@pytest.mark.parametrize("ask", [
    "Add CSV export to the reports page.",
    "Implement a --dry-run flag for the sync command.",
    "please build an admin screen that lists users",
    "Add error handling to the upload endpoint.",
    "Add a bug report form to the settings page.",
    "Create an error page for missing routes.",
    "Add a fixture loader for the test data.",
    "Add rename support to the file panel.",
])
def test_a_bare_feature_ask_takes_the_full_lane(ask: str):
    assert infer_lane(ask, None, None) == ("full", "the ask adds a feature")


@pytest.mark.parametrize("ask", [
    "Fix the broken greeting so it returns hello.",
    "Make value.txt say new.",
    "Add a test that fails when the cache is empty.",
    "Add a null check to fix the crash in parse().",
    "Add unit tests for the parser.",
    "Add the missing test for empty input.",
    "Add a guard for the bug in parse().",
])
def test_a_fix_or_small_ask_stays_fast(ask: str):
    assert infer_lane(ask, None, None)[0] == "fast"


def test_an_existing_ticket_kind_still_decides():
    assert infer_lane("Add CSV export.", "bug", None) == ("fast", "ticket kind is bug")


def test_an_explicit_lane_still_wins():
    assert infer_lane("Add CSV export.", None, "fast") == ("fast", "named with --lane")
