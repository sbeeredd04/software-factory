"""The morning bake sheet: how many of each item to bake for a pickup day."""

from datetime import date

from bakebook.menu import MENU
from bakebook.orders import OrderBook


def bake_totals(book: OrderBook, day: date) -> dict[str, int]:
    """{code: quantity} over every order for day, in menu order, zeros left out."""
    totals = {code: 0 for code in MENU}
    for order in book.orders_on(day):
        for code, qty in order.items.items():
            totals[code] += qty
    return {code: qty for code, qty in totals.items() if qty}


def format_sheet(book: OrderBook, day: date) -> str:
    rows = [f"Bake sheet for {day:%a %d %b %Y}"]
    totals = bake_totals(book, day)
    if not totals:
        rows.append("  nothing to bake")
    for code, qty in totals.items():
        rows.append(f"  {qty:>3} x {MENU[code].name}")
    rows.append(f"  oven slots used: {book.slots_used(day)}/{book.daily_slots}")
    return "\n".join(rows)
