"""Shop commands: add-product, restock, products, sell, sales."""
from __future__ import annotations

from lockbay.commands.common import add_day, command, day_of
from lockbay.services import retail


def _add(conn, args):
    return retail.add_product(conn, args.sku, args.name, args.price, not args.untaxed, day_of(args.on))


def _restock(conn, args):
    return retail.restock(conn, args.sku, args.quantity, day_of(args.on))


def _products(conn, args):
    return retail.product_listing(conn)


def _sell(conn, args):
    return retail.sell(conn, args.items, args.tenant, args.method, day_of(args.on))


def _sales(conn, args):
    return retail.sales_on(conn, day_of(args.on))


def register(sub) -> None:
    p = command(sub, "add-product", _add, "add a shop product: SKU NAME PRICE")
    p.add_argument("sku")
    p.add_argument("name")
    p.add_argument("price")
    p.add_argument("--untaxed", action="store_true")
    add_day(p)
    p = command(sub, "restock", _restock, "add stock: SKU QUANTITY")
    p.add_argument("sku")
    p.add_argument("quantity")
    add_day(p)
    command(sub, "products", _products, "list shop products")
    p = command(sub, "sell", _sell, "sell items: SKU:QTY ...")
    p.add_argument("items", nargs="+")
    p.add_argument("--tenant")
    p.add_argument("--method")
    add_day(p)
    p = command(sub, "sales", _sales, "sales of a day")
    add_day(p)
