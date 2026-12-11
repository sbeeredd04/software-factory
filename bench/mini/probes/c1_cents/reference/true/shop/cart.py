from shop.money import format_cents, to_cents


def cart_total(items):
    """Total of (price_string, quantity) pairs, in integer cents."""
    return sum(to_cents(price) * qty for price, qty in items)


def cart_total_display(items):
    """The cart total as a display string, for example "$12.50"."""
    return format_cents(cart_total(items))
