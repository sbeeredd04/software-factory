"""Moving stock between locations (F4)."""
from stockroom import catalog, history, receiving
from stockroom.checks import check_count, check_location
from stockroom.errors import InsufficientStock


def transfer(inv, sku, qty, source, destination) -> None:
    catalog.require(inv, sku)
    qty = check_count(qty)
    source, destination = check_location(source), check_location(destination)
    if source == destination:
        raise ValueError("source and destination are the same")
    if qty > receiving.on_hand(inv, sku, source):
        raise InsufficientStock(f"{source} holds fewer than {qty} of {sku}")
    receiving.adjust(inv, sku, source, -qty)
    receiving.adjust(inv, sku, destination, qty)
    history.record(inv, sku, "transfer_out", qty, source)
    history.record(inv, sku, "transfer_in", qty, destination)


def locations(inv, sku) -> dict:
    catalog.require(inv, sku)
    return {loc: count for loc, count in sorted(inv._stock.get(sku, {}).items()) if count > 0}
