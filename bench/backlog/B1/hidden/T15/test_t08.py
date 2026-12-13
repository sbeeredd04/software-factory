"""T08 shorter holds."""
import pytest


@pytest.mark.feature("T08")
def test_hold_lasts_three_days(desk):
    # rule: T08.R1
    assert desk.ok("hold A101 ann --on 2026-01-10") == ["unit A101 held for ann until 2026-01-12"]


@pytest.mark.feature("T02", "T08")
def test_short_hold_ends_after_third_day(desk):
    # rule: T08.R1
    # rule: T02.R3
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.fails("move-in A101 bob --on 2026-01-12", 4)
    assert desk.ok("move-in A101 bob --on 2026-01-13")[0] == "lease 1: A101 to bob from 2026-01-13"


@pytest.mark.feature("T02", "T08")
def test_holds_listing_short(desk):
    # rule: T08.R1
    # rule: T02.R5
    desk.ok("hold A102 bob --on 2026-01-10")
    desk.ok("hold A101 ann --on 2026-01-11")
    assert desk.ok("holds --on 2026-01-12") == ["A101 | ann | until 2026-01-13", "A102 | bob | until 2026-01-12"]
    assert desk.ok("holds --on 2026-01-13") == ["A101 | ann | until 2026-01-13"]


@pytest.mark.feature("T08")
def test_at_most_two_holds_per_tenant(desk):
    # rule: T08.R2
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.ok("hold A102 ann --on 2026-01-10")
    desk.fails("hold B201 ann --on 2026-01-11", 4)
    assert desk.ok("hold B201 bob --on 2026-01-11") == ["unit B201 held for bob until 2026-01-13"]


@pytest.mark.feature("T08")
def test_third_hold_once_one_is_over(desk):
    # rule: T08.R2
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.ok("hold A102 ann --on 2026-01-11")
    assert desk.ok("hold B201 ann --on 2026-01-13") == ["unit B201 held for ann until 2026-01-15"]


@pytest.mark.feature("T08")
def test_released_hold_does_not_count(desk):
    # rule: T08.R2
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.ok("hold A102 ann --on 2026-01-10")
    desk.ok("release A101 --on 2026-01-10")
    desk.ok("hold B201 ann --on 2026-01-10")
