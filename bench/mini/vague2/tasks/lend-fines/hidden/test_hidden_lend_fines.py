from datetime import date, timedelta

from lenddesk.cli import main
from lenddesk.fines import fine_cents, half_up, money

DUE = date(2027, 3, 1)


def late(days):
    return DUE + timedelta(days=days)


# req: R01
def test_each_charged_day_costs_thirty_cents():
    assert fine_cents(DUE, late(10)) - fine_cents(DUE, late(9)) == 30


# req: R01
def test_child_pays_fifteen_cents_a_day():
    assert fine_cents(DUE, late(10), "child") - fine_cents(DUE, late(8), "child") == 30


# req: R02
def test_two_days_late_is_free():
    assert fine_cents(DUE, late(1)) == 0
    assert fine_cents(DUE, late(2)) == 0


# req: R02
def test_charged_from_third_day():
    assert fine_cents(DUE, late(3)) == 30
    assert fine_cents(DUE, late(5)) == 90


# req: R03
def test_adult_cap():
    assert fine_cents(DUE, late(365)) == 500


# req: R03
def test_child_cap():
    assert fine_cents(DUE, late(365), "child") == 250


# req: R04
def test_child_pays_half_rounded_up():
    for days in (6, 9, 12):
        assert fine_cents(DUE, late(days), "child") == half_up(fine_cents(DUE, late(days)))


# req: R05
def test_staff_never_pay():
    assert fine_cents(DUE, late(40), "staff") == 0


# req: R06
def test_on_time_and_early_are_free():
    assert fine_cents(DUE, DUE) == 0
    assert fine_cents(DUE, date(2027, 2, 25)) == 0


# req: R08
def test_fine_command_matches_code(capsys):
    assert main(["fine", "--due", "2027-03-01", "--returned", "2027-03-13"]) == 0
    assert f"fine {money(fine_cents(DUE, late(12)))}" in capsys.readouterr().out


# req: R09
def test_closed_days_count_as_late_days():
    # due Friday 5 March, back 7 days later, crosses a Sunday; the same count of days
    # from a due date that is Monday 8 March gives the same fine
    across = fine_cents(date(2027, 3, 5), date(2027, 3, 12))
    weekdays = fine_cents(date(2027, 3, 8), date(2027, 3, 15))
    assert across == fine_cents(DUE, late(7))
    assert across == weekdays
