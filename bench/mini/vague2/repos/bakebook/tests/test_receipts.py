from datetime import date

from bakebook.bakesheet import bake_totals, format_sheet
from bakebook.orders import OrderBook
from bakebook.pricing import price
from bakebook.receipts import format_bill, format_order, money

TUE = date(2027, 3, 2)
SAT = date(2027, 3, 6)


def test_money():
    assert money(1250) == "12.50"
    assert money(-336) == "-3.36"


def test_small_bill_has_no_deposit_line():
    text = format_bill(price({"BAGU": 2}))
    assert "deposit" not in text
    assert text.splitlines()[-1].strip().startswith("total")


def test_order_slip_header():
    order = OrderBook().place("Mira", SAT, {"SOUR": 1}, TUE)
    assert format_order(order).startswith("Order 1 for Mira, pickup Sat 06 Mar")


def test_bake_totals_add_up_orders():
    book = OrderBook()
    book.place("Mira", SAT, {"CROI": 4, "SOUR": 1}, TUE)
    book.place("Jon", SAT, {"CROI": 2}, TUE)
    assert bake_totals(book, SAT) == {"SOUR": 1, "CROI": 6}
    assert "6 x Croissant" in format_sheet(book, SAT)
