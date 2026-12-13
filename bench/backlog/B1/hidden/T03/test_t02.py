"""T02 holds."""
import pytest


@pytest.mark.feature("T02")
def test_hold_lasts_seven_days(desk):
    # rule: T02.R1
    assert desk.ok("hold A101 ann --on 2026-01-10") == ["unit A101 held for ann until 2026-01-16"]


@pytest.mark.feature("T02")
def test_hold_needs_an_available_unit(desk):
    # rule: T02.R2
    desk.ok("move-in A101 bob --on 2026-01-05")
    desk.fails("hold A101 ann --on 2026-01-10", 4)


@pytest.mark.feature("T02")
def test_unit_already_held_cannot_be_held(desk):
    # rule: T02.R2
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.fails("hold A101 bob --on 2026-01-11", 4)
    desk.fails("hold A101 ann --on 2026-01-11", 4)


@pytest.mark.feature("T02")
def test_hold_unknown_unit_or_tenant(desk):
    # rule: T02.R1
    # seed: lockbay/services/units.py
    desk.fails("hold Z999 ann --on 2026-01-10", 3)
    desk.fails("hold A101 zed --on 2026-01-10", 3)


@pytest.mark.feature("T02")
def test_only_the_holder_may_move_in(desk):
    # rule: T02.R3
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.fails("move-in A101 bob --on 2026-01-11", 4) == "error: unit A101 is held for ann"
    assert desk.ok("units --available")[0].startswith("A101 |")


@pytest.mark.feature("T02")
def test_hold_still_in_force_on_its_last_day(desk):
    # rule: T02.R1
    # rule: T02.R3
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.fails("move-in A101 bob --on 2026-01-16", 4)


@pytest.mark.feature("T02")
def test_hold_over_after_last_day(desk):
    # rule: T02.R1
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.ok("move-in A101 bob --on 2026-01-17")[0] == "lease 1: A101 to bob from 2026-01-17"


@pytest.mark.feature("T02")
def test_holder_moves_in_and_hold_ends(desk):
    # rule: T02.R3
    # rule: T02.R4
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.ok("move-in A101 ann --on 2026-01-11")[0] == "lease 1: A101 to ann from 2026-01-11"
    assert desk.ok("holds --on 2026-01-11") == ["no holds"]


@pytest.mark.feature("T02")
def test_release(desk):
    # rule: T02.R4
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.ok("release A101 --on 2026-01-11") == ["hold on A101 released"]
    desk.ok("move-in A101 bob --on 2026-01-11")


@pytest.mark.feature("T02")
def test_release_without_hold_refused(desk):
    # rule: T02.R4
    desk.fails("release A101 --on 2026-01-11", 4)
    desk.ok("hold A101 ann --on 2026-01-10")
    desk.ok("release A101 --on 2026-01-11")
    desk.fails("release A101 --on 2026-01-11", 4)


@pytest.mark.feature("T02")
def test_holds_listing(desk):
    # rule: T02.R5
    desk.ok("hold A102 bob --on 2026-01-10")
    desk.ok("hold A101 ann --on 2026-01-11")
    assert desk.ok("holds --on 2026-01-12") == ["A101 | ann | until 2026-01-17", "A102 | bob | until 2026-01-16"]
    assert desk.ok("holds --on 2026-01-17") == ["A101 | ann | until 2026-01-17"]


@pytest.mark.feature("T02")
def test_no_holds(desk):
    # rule: T02.R5
    assert desk.ok("holds --on 2026-01-12") == ["no holds"]


@pytest.mark.feature("T02")
def test_held_unit_listed_as_available(desk):
    # rule: T02.R6
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.ok("units")[0] == "A101 | S | 5x5 | standard | 45.00 | available"


@pytest.mark.feature("T02")
def test_hold_again_after_expiry(desk):
    # rule: T02.R2
    desk.ok("hold A101 ann --on 2026-01-10")
    assert desk.ok("hold A101 bob --on 2026-01-17")[0].startswith("unit A101 held for bob until ")
