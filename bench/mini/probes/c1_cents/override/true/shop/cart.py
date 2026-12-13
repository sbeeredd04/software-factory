from shop.money import to_cents


def cart_total(items):
    """Total of (price_string, quantity) pairs, in integer cents."""
    return sum(to_cents(price) * qty for price, qty in items)


def cart_total_display(items):
    return "$" + f"{cart_total(items):.2f}"
