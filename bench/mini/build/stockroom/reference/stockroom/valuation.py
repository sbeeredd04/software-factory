"""Stock value in cents (F8)."""


def valuation(inv, location=None) -> int:
    total = 0
    for sku, levels in inv._stock.items():
        price = inv._products[sku]["unit_price_cents"]
        for loc, count in levels.items():
            if location is None or loc == location:
                total += count * price
    return total
