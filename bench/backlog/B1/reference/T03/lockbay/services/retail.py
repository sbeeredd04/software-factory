"""The front-desk shop: locks, boxes and tape sold over the counter.

Products have a SKU (2 to 12 capital letters, digits or dashes), a name, a price and a taxable
flag. Stock is counted in whole items; a sale may not take stock below zero.

A sale lists SKU:QUANTITY items. Its tax is 8.25% of the sum of its taxable lines, rounded half
up once for the whole sale. Retail sales are paid on the spot (cash, card or check) and never go
on a tenant's invoices or balance; naming a tenant only records who bought.
"""
from __future__ import annotations

import re
from fractions import Fraction

from lockbay.core import dates, ids
from lockbay.core.errors import BadInput, NotFound, Refused
from lockbay.core.money import fmt, parse_amount, round_half_up
from lockbay.db import retail_repo
from lockbay.services import audit, payments, tenants

SKU = re.compile(r"^[A-Z0-9-]{2,12}$")
TAX_RATE = Fraction(825, 10000)


def parse_sku(text: str) -> str:
    value = (text or "").strip().upper()
    if not SKU.match(value):
        raise BadInput(f"bad sku: {text!r}")
    return value


def product(conn, sku: str):
    row = retail_repo.product_get(conn, parse_sku(sku))
    if row is None:
        raise NotFound(f"no product {sku}")
    return row


def add_product(conn, sku: str, name: str, price: str, taxable: bool, day: str) -> list[str]:
    sku = parse_sku(sku)
    label = ids.name(name, "product name")
    cents = parse_amount(price)
    if retail_repo.product_get(conn, sku) is not None:
        raise Refused(f"product {sku} already exists")
    retail_repo.product_insert(conn, sku, label, cents, taxable)
    audit.record(conn, day, "add-product", f"{sku} {fmt(cents)}")
    return [f"product {sku} added"]


def restock(conn, sku: str, quantity: str, day_text: str) -> list[str]:
    row = product(conn, sku)
    count = ids.positive_int(quantity, "quantity")
    day = dates.parse_day(day_text).isoformat()
    retail_repo.move_stock(conn, row["sku"], day, count, "restock")
    audit.record(conn, day, "restock", f"{row['sku']} +{count}")
    return [f"{row['sku']} stock {row['stock'] + count}"]


def parse_items(texts: list[str]) -> list[tuple[str, int]]:
    if not texts:
        raise BadInput("a sale needs at least one item")
    items: dict[str, int] = {}
    for text in texts:
        sku_text, _, qty_text = text.partition(":")
        sku = parse_sku(sku_text)
        qty = ids.positive_int(qty_text or "1", "quantity")
        items[sku] = items.get(sku, 0) + qty
    return list(items.items())


def tax_for(taxable_cents: int) -> int:
    return round_half_up(Fraction(taxable_cents) * TAX_RATE)


def sell(conn, item_texts: list[str], tenant_id: str | None, method: str | None, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    how = payments.parse_method(method)
    buyer = tenants.get(conn, tenant_id)["id"] if tenant_id else None
    lines, subtotal, taxable = [], 0, 0
    for sku, qty in parse_items(item_texts):
        row = product(conn, sku)
        if row["stock"] < qty:
            raise Refused(f"only {row['stock']} {sku} in stock")
        amount = row["price_cents"] * qty
        subtotal += amount
        if row["taxable"]:
            taxable += amount
        lines.append((row, qty))
    tax = tax_for(taxable)
    sale_id = retail_repo.sale_insert(conn, day, buyer, how, subtotal, tax)
    for row, qty in lines:
        retail_repo.sale_line_insert(conn, sale_id, row["sku"], qty, row["price_cents"])
        retail_repo.move_stock(conn, row["sku"], day, -qty, f"sale {sale_id}")
    audit.record(conn, day, "sale", f"#{sale_id} {fmt(subtotal + tax)}")
    return [f"sale {sale_id}: {fmt(subtotal)} + tax {fmt(tax)} = {fmt(subtotal + tax)}"]


def product_listing(conn) -> list[str]:
    rows = retail_repo.products(conn)
    if not rows:
        return ["no products"]
    return [f"{row['sku']} | {row['name']} | {fmt(row['price_cents'])} | "
            f"{'taxable' if row['taxable'] else 'untaxed'} | {row['stock']} in stock" for row in rows]


def sales_on(conn, day_text: str) -> list[str]:
    day = dates.parse_day(day_text).isoformat()
    rows = retail_repo.sales_on(conn, day)
    if not rows:
        return ["no sales"]
    out = []
    for row in rows:
        items = ", ".join(f"{line['sku']} x{line['quantity']}" for line in retail_repo.sale_lines(conn, row["id"]))
        total = row["subtotal_cents"] + row["tax_cents"]
        out.append(f"{row['id']} | {row['tenant_id'] or '-'} | {items} | {fmt(total)} | {row['method']}")
    return out
