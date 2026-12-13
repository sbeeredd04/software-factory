"""Retail stock: each product's stock on hand (its stock moves summed), its price and the value
of the stock at that price. With --low N only products with fewer than N on hand are shown."""
from __future__ import annotations

from lockbay.core.errors import BadInput
from lockbay.core.money import fmt
from lockbay.db import retail_repo
from lockbay.db.connection import scalar


def on_hand(conn, sku: str) -> int:
    return scalar(conn, "SELECT SUM(quantity) FROM stock_moves WHERE sku = ?", (sku,), 0)


def report(conn, low: int | None) -> list[str]:
    if low is not None and low <= 0:
        raise BadInput("--low must be more than 0")
    lines, value = [], 0
    for product in retail_repo.products(conn):
        have = on_hand(conn, product["sku"])
        if low is not None and have >= low:
            continue
        worth = have * product["price_cents"]
        value += worth
        lines.append(f"{product['sku']} | {product['name']} | {have} | {fmt(product['price_cents'])} | {fmt(worth)}")
    if not lines:
        return ["no products"] if low is None else ["nothing low"]
    lines.append(f"total | {fmt(value)}")
    return lines
