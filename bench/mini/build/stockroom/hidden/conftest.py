"""Fixtures for the stockroom acceptance tests. Only the public contract in spec.md is used."""
import pytest


@pytest.fixture
def inv():
    from stockroom import Inventory

    return Inventory()


@pytest.fixture
def stocked(inv):
    """Three products, no stock yet."""
    inv.add_product("BOLT-10", "Hex bolt M10", 25)
    inv.add_product("NUT-10", "Hex nut M10", 10)
    inv.add_product("LAMP-3", "Desk lamp", 1999)
    return inv
