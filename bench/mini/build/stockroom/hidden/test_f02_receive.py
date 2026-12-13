"""F2: receiving stock."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F2")


def test_nothing_on_hand_at_first(stocked):
    assert stocked.on_hand("BOLT-10") == 0


def test_receive_into_main_by_default(stocked):
    stocked.receive("BOLT-10", 40)
    assert stocked.on_hand("BOLT-10") == 40
    assert stocked.on_hand("BOLT-10", "MAIN") == 40


def test_receive_into_locations(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.receive("BOLT-10", 15, "ANNEX")
    stocked.receive("BOLT-10", 5, "ANNEX")
    assert stocked.on_hand("BOLT-10") == 60
    assert stocked.on_hand("BOLT-10", "ANNEX") == 20
    assert stocked.on_hand("BOLT-10", "CELLAR") == 0
    assert stocked.on_hand("NUT-10") == 0


@pytest.mark.parametrize("qty", [0, -3, 2.5, True, "4"])
def test_bad_quantity_refused(stocked, qty):
    with pytest.raises(ValueError):
        stocked.receive("BOLT-10", qty)
    assert stocked.on_hand("BOLT-10") == 0


def test_blank_location_refused(stocked):
    with pytest.raises(ValueError):
        stocked.receive("BOLT-10", 3, "  ")


def test_unknown_product(stocked):
    with pytest.raises(sr.UnknownProduct):
        stocked.receive("NOPE-1", 3)
    with pytest.raises(sr.UnknownProduct):
        stocked.on_hand("NOPE-1")
