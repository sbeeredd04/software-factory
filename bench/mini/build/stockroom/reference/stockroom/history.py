"""Per-product movement history (F7)."""
from stockroom import catalog


def record(inv, sku, kind, qty, location) -> None:
    inv._history.setdefault(sku, []).append({"kind": kind, "qty": qty, "location": location})


def history(inv, sku) -> list:
    catalog.require(inv, sku)
    return [dict(entry) for entry in inv._history.get(sku, [])]
