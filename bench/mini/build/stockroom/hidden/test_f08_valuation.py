"""F8: stock value."""
import pytest

pytestmark = pytest.mark.feature("F8")


def test_empty_stock_is_worth_nothing(stocked):
    assert stocked.valuation() == 0


def test_value_across_locations(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.receive("NUT-10", 100, "ANNEX")
    stocked.receive("LAMP-3", 2)
    assert stocked.valuation() == 40 * 25 + 100 * 10 + 2 * 1999


def test_value_at_one_location(stocked):
    stocked.receive("BOLT-10", 40)
    stocked.receive("NUT-10", 100, "ANNEX")
    stocked.receive("BOLT-10", 4, "ANNEX")
    assert stocked.valuation("ANNEX") == 100 * 10 + 4 * 25
    assert stocked.valuation("CELLAR") == 0
