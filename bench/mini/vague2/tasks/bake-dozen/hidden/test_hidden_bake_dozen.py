from datetime import date

from bakebook.orders import OrderBook
from bakebook.pricing import deposit_cents, price


# req: R01
def test_thirteen_pay_for_twelve():
    assert price({"CROI": 13}).total_cents == 12 * 280


# req: R01
def test_one_free_per_full_thirteen():
    assert price({"CROI": 26}).total_cents == 24 * 280
    assert price({"CROI": 25}).total_cents == 24 * 280
    assert price({"SOUR": 39}).total_cents == 36 * 650


# req: R02
def test_no_percentage_discount_left():
    bill = price({"PAIN": 20})
    assert not any("%" in line.label for line in bill.lines)
    assert bill.total_cents == 19 * 310


# req: R03
def test_twelve_pay_full_price():
    assert price({"CROI": 12}).total_cents == 12 * 280
    assert price({"RYE": 24}).total_cents == 23 * 580


# req: R04
def test_free_items_have_their_own_line():
    bill = price({"CROI": 13, "SOUR": 1})
    assert "baker's dozen" in bill.lines[1].label.lower()
    assert bill.lines[1].cents == -280


# req: R05
def test_items_do_not_combine():
    assert price({"CROI": 7, "PAIN": 6}).total_cents == 7 * 280 + 6 * 310


# req: R06
def test_cakes_never_free():
    assert price({"CAKE": 13}).total_cents == 13 * 4200


# req: R07
def test_deposit_follows_free_items():
    bill = price({"CROI": 26, "SOUR": 4})
    assert bill.deposit_cents == deposit_cents(24 * 280 + 4 * 650)


# req: R08
def test_order_book_uses_new_deal():
    order = OrderBook().place("Mira", date(2027, 3, 6), {"CROI": 13}, date(2027, 3, 2))
    assert order.bill.total_cents == 12 * 280
