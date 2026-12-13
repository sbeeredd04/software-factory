"""Money helpers. All amounts inside the shop are integer cents."""
from decimal import ROUND_HALF_UP, Decimal


def to_cents(price):
    """Turn a price string such as "12.50" into integer cents (1250)."""
    return int((Decimal(price) * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def format_cents(cents):
    """Turn integer cents into a display string: 1250 -> "$12.50"."""
    return "$" + f"{cents // 100}.{cents % 100:02d}"
