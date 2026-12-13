from datetime import date

import pytest

from plotshare.fees import annual_bill, due_date, render
from plotshare.model import Member, Plot
from plotshare.money import money, percent_of

ANN = Member(1, "Ann Lee", "A1")


def test_rent_only():
    bill = annual_bill(Plot("A1", 20), ANN, 2026)
    assert [line.cents for line in bill.lines] == [1700]
    assert bill.total_cents == 1700


def test_raised_bed_and_water():
    member = Member(2, "Bo Chan", "B1")
    bill = annual_bill(Plot("B1", 30, raised=True, tap=True), member, 2026)
    assert [line.cents for line in bill.lines] == [2550, 1500, 2400]
    assert bill.total_cents == 6450


def test_concession_line_is_negative_and_last():
    member = Member(2, "Bo Chan", "B1", concession=True)
    bill = annual_bill(Plot("B1", 30, tap=True), member, 2026)
    assert bill.lines[-1].cents < 0
    assert bill.lines[-1].label.startswith("Concession")


def test_member_must_hold_the_plot():
    with pytest.raises(ValueError):
        annual_bill(Plot("B2", 30), ANN, 2026)

def test_due_date_is_first_of_march():
    assert due_date(2026) == date(2026, 3, 1)


def test_paid_on_is_recorded_and_printed():
    bill = annual_bill(Plot("A1", 20), ANN, 2026, paid_on=date(2026, 2, 14))
    assert bill.paid_on == date(2026, 2, 14)
    text = render(bill, "Ann Lee")
    assert "Paid 14/02/2026" in text
    assert "Due 01/03/2026" in text
    assert "17.00" in text


def test_percent_of_rounds_half_up():
    assert percent_of(2635, 10) == 264
    assert percent_of(2625, 10) == 263
    assert percent_of(0, 30) == 0


def test_money():
    assert money(12345) == "123.45"
    assert money(-5) == "-0.05"
