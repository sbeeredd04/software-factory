"""Receiving stock and on-hand counts (F2)."""
from stockroom import catalog, history
from stockroom.checks import check_count, check_location


def adjust(inv, sku, location, delta) -> None:
    levels = inv._stock.setdefault(sku, {})
    levels[location] = levels.get(location, 0) + delta
    if levels[location] == 0:
        del levels[location]


def receive(inv, sku, qty, location="MAIN") -> None:
    catalog.require(inv, sku)
    qty = check_count(qty)
    location = check_location(location)
    adjust(inv, sku, location, qty)
    history.record(inv, sku, "receive", qty, location)


def on_hand(inv, sku, location=None) -> int:
    catalog.require(inv, sku)
    levels = inv._stock.get(sku, {})
    if location is None:
        return sum(levels.values())
    return levels.get(location, 0)
