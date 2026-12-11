"""Printed bills and order slips."""

from bakebook.pricing import Bill

WIDTH = 40


def money(cents: int) -> str:
    """Cents as a decimal string, for example 1250 -> '12.50'."""
    sign = "-" if cents < 0 else ""
    whole, part = divmod(abs(cents), 100)
    return f"{sign}{whole}.{part:02d}"


def _row(label: str, cents: int) -> str:
    amount = money(cents)
    return "  " + label + " " * max(1, WIDTH - len(label) - len(amount)) + amount


def format_bill(bill: Bill, title: str = "Saltmarsh Bakery") -> str:
    rows = [title]
    rows.extend(_row(line.label, line.cents) for line in bill.lines)
    rows.append(_row("total", bill.total_cents))
    if bill.deposit_cents:
        rows.append(_row("deposit", bill.deposit_cents))
        rows.append(_row("due at pickup", bill.balance_cents))
    return "\n".join(rows)


def format_order(order) -> str:
    title = f"Order {order.id} for {order.customer}, pickup {order.pickup:%a %d %b}"
    return format_bill(order.bill, title)
