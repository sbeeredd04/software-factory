"""F1: product list."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F1")


def test_product_lookup(inv):
    inv.add_product("BOLT-10", "Hex bolt M10", 25)
    assert inv.product("BOLT-10") == {"sku": "BOLT-10", "name": "Hex bolt M10", "unit_price_cents": 25}


def test_products_sorted(stocked):
    assert stocked.products() == ["BOLT-10", "LAMP-3", "NUT-10"]


def test_empty_product_list(inv):
    assert inv.products() == []


@pytest.mark.parametrize("sku", ["AB", "bolt-10", "A" * 21, "BO LT", "", "BOLT_10"])
def test_bad_sku_refused(inv, sku):
    with pytest.raises(ValueError):
        inv.add_product(sku, "Thing", 10)
    assert inv.products() == []


def test_longest_and_shortest_sku_accepted(inv):
    inv.add_product("A" * 20, "Long", 1)
    inv.add_product("A-1", "Short", 0)
    assert inv.products() == ["A-1", "A" * 20]


def test_duplicate_sku_refused(inv):
    inv.add_product("BOLT-10", "Hex bolt M10", 25)
    with pytest.raises(ValueError):
        inv.add_product("BOLT-10", "Other", 30)
    assert inv.product("BOLT-10")["name"] == "Hex bolt M10"


@pytest.mark.parametrize("name,price", [("  ", 10), ("Bolt", -1), ("Bolt", 2.5), ("Bolt", True), ("Bolt", "10")])
def test_bad_name_or_price_refused(inv, name, price):
    with pytest.raises(ValueError):
        inv.add_product("BOLT-10", name, price)


def test_unknown_product(inv):
    assert issubclass(sr.UnknownProduct, sr.StockError)
    with pytest.raises(sr.UnknownProduct):
        inv.product("NOPE-1")
