"""F7: movement history."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F7")


def test_empty_history(stocked):
    assert stocked.history("BOLT-10") == []


def test_receive_ship_and_move_recorded_in_order(stocked):
    stocked.receive("BOLT-10", 10)
    stocked.ship("BOLT-10", 2)
    stocked.transfer("BOLT-10", 3, "MAIN", "ANNEX")
    assert stocked.history("BOLT-10") == [
        {"kind": "receive", "qty": 10, "location": "MAIN"},
        {"kind": "ship", "qty": 2, "location": "MAIN"},
        {"kind": "transfer_out", "qty": 3, "location": "MAIN"},
        {"kind": "transfer_in", "qty": 3, "location": "ANNEX"},
    ]
    assert stocked.history("NUT-10") == []


def test_fulfil_recorded_per_location(stocked):
    stocked.receive("BOLT-10", 2)
    stocked.receive("BOLT-10", 5, "ANNEX")
    stocked.reserve("ORD-1", "BOLT-10", 4)
    stocked.fulfil("ORD-1")
    assert stocked.history("BOLT-10")[-2:] == [
        {"kind": "fulfil", "qty": 2, "location": "MAIN"},
        {"kind": "fulfil", "qty": 2, "location": "ANNEX"},
    ]


def test_refused_operations_leave_no_trace(stocked):
    stocked.receive("BOLT-10", 1)
    for call in (lambda: stocked.ship("BOLT-10", 5), lambda: stocked.transfer("BOLT-10", 5, "MAIN", "X")):
        with pytest.raises(sr.InsufficientStock):
            call()
    assert len(stocked.history("BOLT-10")) == 1


def test_history_is_a_copy(stocked):
    stocked.receive("BOLT-10", 1)
    stocked.history("BOLT-10").clear()
    assert len(stocked.history("BOLT-10")) == 1


def test_unknown_product(stocked):
    with pytest.raises(sr.UnknownProduct):
        stocked.history("NOPE-1")
