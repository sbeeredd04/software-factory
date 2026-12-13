"""F5: reservations for orders."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F5")


def test_reserve_lowers_available_not_on_hand(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 4)
    assert stocked.available("BOLT-10") == 6
    assert stocked.on_hand("BOLT-10") == 10


def test_cannot_reserve_more_than_available(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 8)
    with pytest.raises(sr.InsufficientStock):
        stocked.reserve("ORD-2", "BOLT-10", 3)
    assert stocked.available("BOLT-10") == 2


def test_shipping_cannot_take_reserved_units(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 8)
    with pytest.raises(sr.InsufficientStock):
        stocked.ship("BOLT-10", 3)
    stocked.ship("BOLT-10", 2)
    assert stocked.on_hand("BOLT-10") == 8


def test_fulfil_ships_main_first_then_alphabetical(stocked):
    stocked.receive("BOLT-10", 3)
    stocked.receive("BOLT-10", 4, "B-DOCK")
    stocked.receive("BOLT-10", 5, "A-YARD")
    stocked.reserve("ORD-1", "BOLT-10", 10)
    assert stocked.fulfil("ORD-1") == {"MAIN": 3, "A-YARD": 5, "B-DOCK": 2}
    assert stocked.on_hand("BOLT-10") == 2
    assert stocked.available("BOLT-10") == 2


def test_cancel_releases_units(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 10)
    stocked.cancel("ORD-1")
    assert stocked.available("BOLT-10") == 10
    with pytest.raises(KeyError):
        stocked.fulfil("ORD-1")


def test_unknown_order(stocked):
    with pytest.raises(KeyError):
        stocked.cancel("ORD-9")
    with pytest.raises(KeyError):
        stocked.fulfil("ORD-9")


def test_duplicate_order_id_refused(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 1)
    with pytest.raises(ValueError):
        stocked.reserve("ORD-1", "BOLT-10", 1)
    assert stocked.available("BOLT-10") == 9


def test_unknown_product(stocked):
    with pytest.raises(sr.UnknownProduct):
        stocked.reserve("ORD-1", "NOPE-1", 1)
    with pytest.raises(sr.UnknownProduct):
        stocked.available("NOPE-1")
