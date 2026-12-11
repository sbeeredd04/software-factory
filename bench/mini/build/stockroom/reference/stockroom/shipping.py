"""Shipping stock (F3)."""
from stockroom import catalog, history, receiving, reservations
from stockroom.checks import check_count, check_location
from stockroom.errors import InsufficientStock


def ship(inv, sku, qty, location="MAIN") -> None:
    catalog.require(inv, sku)
    qty = check_count(qty)
    location = check_location(location)
    if qty > receiving.on_hand(inv, sku, location):
        raise InsufficientStock(f"{location} holds fewer than {qty} of {sku}")
    if qty > receiving.on_hand(inv, sku) - reservations.reserved(inv, sku):
        raise InsufficientStock(f"only {receiving.on_hand(inv, sku) - reservations.reserved(inv, sku)} of {sku} unreserved")
    receiving.adjust(inv, sku, location, -qty)
    history.record(inv, sku, "ship", qty, location)
