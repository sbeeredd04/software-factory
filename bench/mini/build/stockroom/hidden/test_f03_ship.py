"""F3: shipping stock."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F3")


def test_ship_from_main(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.ship("BOLT-10", 15)
    assert stocked.on_hand("BOLT-10") == 25


def test_ship_from_location(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.receive("BOLT-10", 10, "ANNEX")
    stocked.ship("BOLT-10", 10, "ANNEX")
    assert stocked.on_hand("BOLT-10", "ANNEX") == 0
    assert stocked.on_hand("BOLT-10") == 40


def test_ship_everything(stocked):
    stocked.receive("LAMP-3", 2)
    stocked.ship("LAMP-3", 2)
    assert stocked.on_hand("LAMP-3") == 0


def test_shipping_too_much_changes_nothing(stocked):
    assert issubclass(sr.InsufficientStock, sr.StockError)
    stocked.receive("BOLT-10", 5)
    stocked.receive("BOLT-10", 50, "ANNEX")
    with pytest.raises(sr.InsufficientStock):
        stocked.ship("BOLT-10", 6)
    assert stocked.on_hand("BOLT-10", "MAIN") == 5
    assert stocked.on_hand("BOLT-10") == 55


def test_bad_quantity_refused(stocked):
    stocked.receive("BOLT-10", 5)
    with pytest.raises(ValueError):
        stocked.ship("BOLT-10", 0)


def test_unknown_product(stocked):
    with pytest.raises(sr.UnknownProduct):
        stocked.ship("NOPE-1", 1)
