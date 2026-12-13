"""Rows of the retail tables: products, sales, sale lines and stock moves."""
from __future__ import annotations

import sqlite3

from lockbay.db.connection import all_rows, one


def product_get(conn: sqlite3.Connection, sku: str) -> sqlite3.Row | None:
    return one(conn, "SELECT * FROM products WHERE sku = ?", (sku,))


def product_insert(conn, sku: str, name: str, price_cents: int, taxable: bool) -> None:
    conn.execute("INSERT INTO products (sku, name, price_cents, taxable, stock) VALUES (?, ?, ?, ?, 0)",
                 (sku, name, price_cents, 1 if taxable else 0))


def product_price(conn, sku: str, price_cents: int) -> None:
    conn.execute("UPDATE products SET price_cents = ? WHERE sku = ?", (price_cents, sku))


def products(conn) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM products ORDER BY sku")


def move_stock(conn, sku: str, day: str, quantity: int, reason: str) -> None:
    conn.execute("UPDATE products SET stock = stock + ? WHERE sku = ?", (quantity, sku))
    conn.execute("INSERT INTO stock_moves (sku, day, quantity, reason) VALUES (?, ?, ?, ?)",
                 (sku, day, quantity, reason))


def stock_moves(conn, sku: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM stock_moves WHERE sku = ? ORDER BY day, id", (sku,))


def sale_insert(conn, day: str, tenant_id: str | None, method: str, subtotal: int, tax: int) -> int:
    cur = conn.execute("INSERT INTO sales (day, tenant_id, method, subtotal_cents, tax_cents) VALUES (?, ?, ?, ?, ?)",
                       (day, tenant_id, method, subtotal, tax))
    return cur.lastrowid


def sale_line_insert(conn, sale_id: int, sku: str, quantity: int, price_cents: int) -> None:
    conn.execute("INSERT INTO sale_lines (sale_id, sku, quantity, price_cents) VALUES (?, ?, ?, ?)",
                 (sale_id, sku, quantity, price_cents))


def sales_on(conn, day: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM sales WHERE day = ? ORDER BY id", (day,))


def sales_between(conn, first: str, last: str) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM sales WHERE day BETWEEN ? AND ? ORDER BY day, id", (first, last))


def sale_lines(conn, sale_id: int) -> list[sqlite3.Row]:
    return all_rows(conn, "SELECT * FROM sale_lines WHERE sale_id = ? ORDER BY id", (sale_id,))
