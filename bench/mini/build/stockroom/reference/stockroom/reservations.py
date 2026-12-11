"""Reservations for orders (F5)."""
from stockroom import catalog, history, receiving
from stockroom.checks import check_count
from stockroom.errors import InsufficientStock


def reserved(inv, sku) -> int:
    return sum(order["qty"] for order in inv._orders.values() if order["sku"] == sku)


def available(inv, sku) -> int:
    return receiving.on_hand(inv, sku) - reserved(inv, sku)


def reserve(inv, order_id, sku, qty) -> None:
    catalog.require(inv, sku)
    qty = check_count(qty)
    if not isinstance(order_id, str) or not order_id.strip():
        raise ValueError("order id must be non-blank text")
    if order_id in inv._orders:
        raise ValueError(f"order {order_id} already exists")
    if qty > available(inv, sku):
        raise InsufficientStock(f"only {available(inv, sku)} of {sku} available")
    inv._orders[order_id] = {"sku": sku, "qty": qty}


def fulfil(inv, order_id) -> dict:
    if order_id not in inv._orders:
        raise KeyError(order_id)
    order = inv._orders.pop(order_id)
    sku, remaining = order["sku"], order["qty"]
    levels = inv._stock.get(sku, {})
    order_of_locations = (["MAIN"] if "MAIN" in levels else []) + sorted(loc for loc in levels if loc != "MAIN")
    shipped = {}
    for location in order_of_locations:
        take = min(remaining, levels.get(location, 0))
        if take:
            receiving.adjust(inv, sku, location, -take)
            history.record(inv, sku, "fulfil", take, location)
            shipped[location] = take
            remaining -= take
    return shipped


def cancel(inv, order_id) -> None:
    if order_id not in inv._orders:
        raise KeyError(order_id)
    del inv._orders[order_id]
