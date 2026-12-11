"""F6: reorder alerts."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F6")


def test_at_reorder_point_is_listed(stocked):
    stocked.receive("BOLT-10", 5)
    stocked.set_reorder_point("BOLT-10", 5)
    assert stocked.reorder_report() == [("BOLT-10", 5)]


def test_above_reorder_point_not_listed(stocked):
    stocked.receive("BOLT-10", 6)
    stocked.set_reorder_point("BOLT-10", 5)
    assert stocked.reorder_report() == []


def test_products_without_a_point_never_listed(stocked):
    stocked.set_reorder_point("NUT-10", 0)
    assert stocked.reorder_report() == [("NUT-10", 0)]


def test_report_in_sku_order_and_uses_available(stocked):
    stocked.receive("NUT-10", 100)
    stocked.receive("LAMP-3", 2)
    stocked.receive("BOLT-10", 20)
    for sku in ("NUT-10", "LAMP-3", "BOLT-10"):
        stocked.set_reorder_point(sku, 10)
    stocked.reserve("ORD-1", "BOLT-10", 15)
    assert stocked.reorder_report() == [("BOLT-10", 5), ("LAMP-3", 2)]


def test_bad_reorder_point_refused(stocked):
    with pytest.raises(ValueError):
        stocked.set_reorder_point("BOLT-10", -1)
    with pytest.raises(sr.UnknownProduct):
        stocked.set_reorder_point("NOPE-1", 3)
