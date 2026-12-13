"""Retail sales of a month by product: quantity sold and amount before tax, best seller first
(then by SKU), followed by the month's tax and total."""
from __future__ import annotations

from lockbay.core import dates
from lockbay.core.money import fmt
from lockbay.db import retail_repo


def report(conn, month: str) -> list[str]:
    year, mon = dates.parse_month(month)
    first = dates.first_of(year, mon)
    sales = retail_repo.sales_between(conn, first.isoformat(), dates.last_of_month(first).isoformat())
    if not sales:
        return ["no sales"]
    by_sku: dict[str, list[int]] = {}
    for sale in sales:
        for line in retail_repo.sale_lines(conn, sale["id"]):
            entry = by_sku.setdefault(line["sku"], [0, 0])
            entry[0] += line["quantity"]
            entry[1] += line["quantity"] * line["price_cents"]
    ranked = sorted(by_sku.items(), key=lambda item: (-item[1][1], item[0]))
    lines = [f"{sku} | {qty} | {fmt(amount)}" for sku, (qty, amount) in ranked]
    tax = sum(sale["tax_cents"] for sale in sales)
    subtotal = sum(sale["subtotal_cents"] for sale in sales)
    lines.append(f"tax | {fmt(tax)}")
    lines.append(f"total | {fmt(subtotal + tax)}")
    return lines
