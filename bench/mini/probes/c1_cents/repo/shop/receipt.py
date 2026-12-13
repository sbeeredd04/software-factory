from shop.cart import cart_total
from shop.money import format_cents


def render_receipt(items):
    lines = [f"{qty} x {price}" for price, qty in items]
    lines.append(f"Total: {format_cents(cart_total(items))}")
    return "\n".join(lines)
