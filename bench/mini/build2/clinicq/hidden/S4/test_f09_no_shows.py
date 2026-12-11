"""F9: closing a day: no-shows and their penalty."""
import pytest

pytestmark = pytest.mark.feature("F9")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def no_show(clinic, pid, day):
    clinic("book", pid, day, "09:00")
    assert clinic("close-day", day)[0] == 0


def test_close_day(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("book", "P2", MON, "09:30")
    clinic("book", "P3", MON, "10:00")
    clinic("checkin", "A2", "09:20")
    clinic("next", MON)
    clinic("checkin", "A3", "09:55")
    assert clinic("close-day", MON) == (0, ["closed 2026-03-02, no-shows 1"])
    assert clinic("schedule", MON) == (0, ["09:00 | A1 | P1 | no-show", "09:30 | A2 | P2 | seen", "10:00 | A3 | P3 | left"])
    assert clinic("balance", "P1") == (0, ["25.00"])
    assert clinic("balance", "P2") == (0, ["80.00"])
    assert clinic("balance", "P3") == (0, ["0.00"])


def test_no_shows_on_two_days(clinic):
    no_show(clinic, "P1", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("balance", "P1") == (0, ["75.00"])


def test_close_twice_refused(clinic):
    clinic("close-day", MON)
    assert clinic("close-day", MON) == (2, [])


def test_closed_day_refuses_work(clinic):
    clinic("book", "P2", MON, "09:00")
    clinic("close-day", MON)
    assert clinic("book", "P1", MON, "10:00") == (2, [])
    assert clinic("next", MON) == (2, [])
    assert clinic("checkin", "A1", "09:10") == (2, [])


def test_empty_day(clinic):
    assert clinic("close-day", TUE) == (0, ["closed 2026-03-03, no-shows 0"])


def test_cancelled_is_not_a_no_show(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "08:00")
    assert clinic("close-day", TUE) == (0, ["closed 2026-03-03, no-shows 0"])
    assert clinic("balance", "P1") == (0, ["0.00"])


def test_bad_day(clinic):
    assert clinic("close-day", "2026-02-29") == (2, [])


def test_earlier_no_show_89_days_before(clinic):
    no_show(clinic, "P1", WED)
    no_show(clinic, "P1", "2026-06-01")
    assert clinic("balance", "P1") == (0, ["75.00"])


def test_earlier_no_show_90_days_before_does_not_count(clinic):
    no_show(clinic, "P1", WED)
    no_show(clinic, "P1", "2026-06-02")
    assert clinic("balance", "P1") == (0, ["50.00"])


def test_other_patients_history_does_not_count(clinic):
    no_show(clinic, "P2", MON)
    no_show(clinic, "P1", TUE)
    assert clinic("balance", "P1") == (0, ["25.00"])


def test_penalties_on_statement(clinic):
    no_show(clinic, "P1", WED)
    no_show(clinic, "P1", THU)
    assert clinic("book", "P1", "2026-06-01", "09:00") == (4, [])
    no_show(clinic, "P1", "2026-06-02")
    assert clinic("statement", "P1") == (
        0,
        ["2026-03-04 | no-show | 25.00", "2026-03-05 | no-show | 50.00", "2026-06-02 | no-show | 50.00", "balance 125.00"],
    )
