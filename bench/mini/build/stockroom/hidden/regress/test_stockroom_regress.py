"""Earlier features must behave exactly as before once later features are built."""
import pytest


@pytest.mark.feature("F3", "F5")
def test_plain_shipping_unchanged_without_reservations(stocked):
    stocked.receive("BOLT-10", 7)
    stocked.ship("BOLT-10", 7)
    assert stocked.on_hand("BOLT-10") == 0


@pytest.mark.feature("F2", "F4")
def test_on_hand_totals_after_moves(stocked):
    stocked.receive("NUT-10", 30)
    stocked.transfer("NUT-10", 10, "MAIN", "ANNEX")
    stocked.transfer("NUT-10", 4, "ANNEX", "CELLAR")
    assert (stocked.on_hand("NUT-10"), stocked.on_hand("NUT-10", "ANNEX")) == (30, 6)


@pytest.mark.feature("F4", "F5")
def test_moving_reserved_stock_then_fulfilling(stocked):
    stocked.receive("BOLT-10", 6)
    stocked.reserve("ORD-1", "BOLT-10", 6)
    stocked.transfer("BOLT-10", 6, "MAIN", "ANNEX")
    assert stocked.fulfil("ORD-1") == {"ANNEX": 6}
    assert stocked.locations("BOLT-10") == {}


@pytest.mark.feature("F6", "F5")
def test_reorder_report_follows_cancel_and_fulfil(stocked):
    stocked.receive("LAMP-3", 10)
    stocked.set_reorder_point("LAMP-3", 4)
    stocked.reserve("ORD-1", "LAMP-3", 6)
    assert stocked.reorder_report() == [("LAMP-3", 4)]
    stocked.cancel("ORD-1")
    assert stocked.reorder_report() == []
    stocked.reserve("ORD-2", "LAMP-3", 7)
    stocked.fulfil("ORD-2")
    assert stocked.reorder_report() == [("LAMP-3", 3)]


@pytest.mark.feature("F7", "F10")
def test_failed_batch_leaves_history_alone(stocked):
    stocked.receive("BOLT-10", 1)
    with pytest.raises(Exception):
        stocked.import_batch("receive,BOLT-10,5,MAIN\nship,BOLT-10,99,MAIN\n")
    assert stocked.history("BOLT-10") == [{"kind": "receive", "qty": 1, "location": "MAIN"}]


@pytest.mark.feature("F7", "F10")
def test_batch_movements_recorded_like_direct_calls(stocked):
    stocked.import_batch("receive,BOLT-10,5,MAIN\ntransfer,BOLT-10,2,MAIN,ANNEX\n")
    assert [e["kind"] for e in stocked.history("BOLT-10")] == ["receive", "transfer_out", "transfer_in"]


@pytest.mark.feature("F8", "F5")
def test_reserved_units_still_count_in_value(stocked):
    stocked.receive("LAMP-3", 3)
    stocked.reserve("ORD-1", "LAMP-3", 3)
    assert stocked.valuation() == 3 * 1999


@pytest.mark.feature("F9", "F5", "F6", "F7")
def test_round_trip_keeps_orders_points_and_history(stocked, tmp_path):
    from stockroom import Inventory

    stocked.receive("BOLT-10", 10)
    stocked.reserve("ORD-1", "BOLT-10", 4)
    stocked.set_reorder_point("BOLT-10", 6)
    path = tmp_path / "inv.json"
    stocked.save(path)
    loaded = Inventory.load(path)
    assert loaded.available("BOLT-10") == 6
    assert loaded.reorder_report() == [("BOLT-10", 6)]
    assert loaded.history("BOLT-10") == stocked.history("BOLT-10")
    assert loaded.fulfil("ORD-1") == {"MAIN": 4}


@pytest.mark.feature("F1", "F9")
def test_product_lookup_unchanged_after_load(stocked, tmp_path):
    from stockroom import Inventory

    stocked.save(tmp_path / "inv.json")
    loaded = Inventory.load(tmp_path / "inv.json")
    with pytest.raises(ValueError):
        loaded.add_product("BOLT-10", "Again", 1)
    assert loaded.product("NUT-10")["unit_price_cents"] == 10
