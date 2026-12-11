from datetime import date

import pytest

from bakebook.orders import OrderBook

TUE = date(2027, 3, 2)
SAT = date(2027, 3, 6)


def test_place_and_collect():
    book = OrderBook()
    order = book.place("Mira", SAT, {"SOUR": 2}, TUE)
    assert order.id == 1
    assert book.orders_on(SAT) == [order]
    assert book.collect(1).status == "collected"
    with pytest.raises(ValueError):
        book.collect(1)


def test_closed_on_monday():
    with pytest.raises(ValueError):
        OrderBook().place("Mira", date(2027, 3, 8), {"SOUR": 1}, TUE)


def test_cake_needs_notice():
    with pytest.raises(ValueError):
        OrderBook().place("Mira", date(2027, 3, 4), {"CAKE": 1}, TUE)


def test_oven_capacity():
    book = OrderBook(daily_slots=10)
    book.place("Mira", SAT, {"CAKE": 1}, TUE)
    assert book.slots_used(SAT) == 6
    with pytest.raises(ValueError):
        book.place("Jon", SAT, {"SOUR": 3}, TUE)


def test_unknown_order():
    with pytest.raises(ValueError):
        OrderBook().get(7)
