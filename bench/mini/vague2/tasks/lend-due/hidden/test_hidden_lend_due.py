from datetime import date

from lenddesk.catalog import sample_catalog
from lenddesk.cli import main
from lenddesk.loans import Desk, due_date
from lenddesk.members import Members


def make_desk():
    members = Members()
    members.add("C1", "Ada Fenn")
    return Desk(sample_catalog(), members)


# req: R01
def test_dvd_due_on_sunday_moves_to_monday():
    loan = make_desk().checkout("C1", "D001", date(2027, 3, 4))
    assert loan.due == date(2027, 3, 8)


# req: R01
def test_another_sunday_due_date_moves():
    # out Thursday 11 March, three days later is Sunday 14 March
    loan = make_desk().checkout("C1", "D001", date(2027, 3, 11))
    assert loan.due == date(2027, 3, 15)


# req: R02
def test_book_due_on_closed_date_moves():
    loan = make_desk().checkout("C1", "B003", date(2027, 3, 8))
    assert loan.due == date(2027, 3, 30)


# req: R03
def test_several_closed_days_in_a_row():
    loan = make_desk().checkout("C1", "D001", date(2027, 12, 22))
    assert loan.due == date(2027, 12, 28)


# req: R04
def test_moves_later_not_earlier():
    # 21 days from Friday 3 December is Friday 24 December, a closed date
    assert due_date("book", date(2027, 12, 3)) == date(2027, 12, 28)


# req: R05
def test_renewal_lands_on_open_day():
    desk = make_desk()
    desk.checkout("C1", "B003", date(2027, 3, 1))
    loan = desk.renew("B003", date(2027, 3, 8))
    assert loan.due == date(2027, 3, 30)


# req: R06
def test_open_day_due_dates_unchanged():
    assert due_date("book", date(2027, 3, 1)) == date(2027, 3, 22)
    assert due_date("dvd", date(2027, 3, 3)) == date(2027, 3, 6)


# req: R07
def test_return_on_moved_due_date_is_not_late():
    desk = make_desk()
    desk.checkout("C1", "D001", date(2027, 3, 4))
    _, fine = desk.checkin("D001", date(2027, 3, 8))
    assert fine == 0


# req: R08
def test_due_command_prints_weekday(capsys):
    assert main(["due", "book", "2027-03-08"]) == 0
    assert "due Tue 30 Mar 2027" in capsys.readouterr().out


# req: R09
def test_due_date_function_moves_sunday():
    assert due_date("dvd", date(2027, 3, 4)) == date(2027, 3, 8)
