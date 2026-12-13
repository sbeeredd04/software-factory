from datetime import date

import pytest

from bakebook.orders import OrderBook

TUE = date(2027, 3, 2)
THU = date(2027, 3, 11)
FRI = date(2027, 3, 12)
SAT = date(2027, 3, 13)


def cake_order(book=None):
    book = book or OrderBook()
    order = book.place("Mira", SAT, {"CAKE": 2}, TUE)
    return book, order


# req: R01
def test_cancel_returns_refund_in_cents():
    book, order = cake_order()
    refund = book.cancel(order.id, TUE)
    assert isinstance(refund, int)
    assert 0 <= refund <= order.deposit_cents


# req: R01
def test_cancel_order_without_deposit():
    book = OrderBook()
    order = book.place("Jon", SAT, {"BAGU": 2}, TUE)
    assert book.cancel(order.id, TUE) == 0


# req: R02
def test_two_days_notice_full_refund():
    book, order = cake_order()
    assert order.deposit_cents > 0
    assert book.cancel(order.id, THU) == order.deposit_cents


# req: R02
def test_late_cancel_keeps_deposit():
    book, order = cake_order()
    assert book.cancel(order.id, FRI) == 0
    book, order = cake_order()
    assert book.cancel(order.id, SAT) == 0


# req: R03
def test_status_cancelled():
    book, order = cake_order()
    book.cancel(order.id, TUE)
    assert book.get(order.id).status == "cancelled"


# req: R04
def test_collected_cannot_cancel():
    book, order = cake_order()
    book.collect(order.id)
    with pytest.raises(ValueError):
        book.cancel(order.id, SAT)


# req: R05
def test_cancel_twice():
    book, order = cake_order()
    book.cancel(order.id, TUE)
    with pytest.raises(ValueError):
        book.cancel(order.id, TUE)


# req: R06
def test_cancel_frees_oven_slots():
    book, order = cake_order(OrderBook(daily_slots=12))
    with pytest.raises(ValueError):
        book.place("Jon", SAT, {"SOUR": 1}, TUE)
    book.cancel(order.id, TUE)
    assert book.slots_used(SAT) == 0
    book.place("Jon", SAT, {"CAKE": 2}, TUE)


# req: R07
def test_cancelled_left_off_bake_list():
    book, order = cake_order()
    other = book.place("Jon", SAT, {"SOUR": 2}, TUE)
    book.cancel(order.id, TUE)
    assert book.orders_on(SAT) == [other]


# req: R08
def test_unknown_order():
    with pytest.raises(ValueError):
        OrderBook().cancel(99, TUE)
