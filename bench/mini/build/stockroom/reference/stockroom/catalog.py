"""Products (F1)."""
import re

from stockroom.checks import check_count
from stockroom.errors import UnknownProduct

SKU = re.compile(r"^[A-Z0-9-]{3,20}$")


def add_product(inv, sku, name, unit_price_cents) -> None:
    if not isinstance(sku, str) or not SKU.match(sku):
        raise ValueError(f"bad SKU: {sku!r}")
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must be non-blank")
    check_count(unit_price_cents, minimum=0, what="price")
    if sku in inv._products:
        raise ValueError(f"SKU {sku} already registered")
    inv._products[sku] = {"name": name.strip(), "unit_price_cents": unit_price_cents}
    inv._stock[sku] = {}


def require(inv, sku) -> None:
    if sku not in inv._products:
        raise UnknownProduct(sku)


def product(inv, sku) -> dict:
    require(inv, sku)
    return {"sku": sku, **inv._products[sku]}


def products(inv) -> list:
    return sorted(inv._products)
