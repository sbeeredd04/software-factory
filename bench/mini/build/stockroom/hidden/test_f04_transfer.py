"""F4: moving stock between locations."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F4")


def test_move_keeps_total(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.transfer("BOLT-10", 15, "MAIN", "ANNEX")
    assert stocked.on_hand("BOLT-10", "MAIN") == 25
    assert stocked.on_hand("BOLT-10", "ANNEX") == 15
    assert stocked.on_hand("BOLT-10") == 40


def test_locations_lists_only_holding_locations(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.transfer("BOLT-10", 10, "MAIN", "ANNEX")
    stocked.receive("BOLT-10", 3, "CELLAR")
    assert stocked.locations("BOLT-10") == {"ANNEX": 10, "CELLAR": 3}
    assert stocked.locations("NUT-10") == {}


def test_moving_too_much_changes_nothing(stocked):
    stocked.receive("BOLT-10", 4)
    with pytest.raises(sr.InsufficientStock):
        stocked.transfer("BOLT-10", 5, "MAIN", "ANNEX")
    assert stocked.locations("BOLT-10") == {"MAIN": 4}


def test_same_location_refused(stocked):
    stocked.receive("BOLT-10", 4)
    with pytest.raises(ValueError):
        stocked.transfer("BOLT-10", 1, "MAIN", "MAIN")


def test_unknown_product(stocked):
    with pytest.raises(sr.UnknownProduct):
        stocked.transfer("NOPE-1", 1, "MAIN", "ANNEX")
    with pytest.raises(sr.UnknownProduct):
        stocked.locations("NOPE-1")
