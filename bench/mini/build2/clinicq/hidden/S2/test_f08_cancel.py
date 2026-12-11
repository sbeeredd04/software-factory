"""F8: cancel appointments; late cancels cost a fee."""
import pytest

pytestmark = pytest.mark.feature("F8")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_early_cancel_is_free(clinic):
    clinic("book", "P1", TUE, "09:00")
    assert clinic("cancel", "A1", MON, "08:00") == (0, ["cancelled"])
    assert clinic("balance", "P1") == (0, ["0.00"])


def test_exactly_24_hours_is_free(clinic):
    clinic("book", "P1", TUE, "09:00")
    assert clinic("cancel", "A1", MON, "09:00") == (0, ["cancelled"])


def test_late_cancel_costs_30(clinic):
    clinic("book", "P1", TUE, "09:00")
    assert clinic("cancel", "A1", MON, "09:01") == (0, ["cancelled, fee 30.00"])
    assert clinic("balance", "P1") == (0, ["30.00"])


def test_hours_count_over_the_weekend(clinic):
    clinic("book", "P1", "2026-03-09", "09:00")
    assert clinic("cancel", "A1", "2026-03-08", "10:00") == (0, ["cancelled, fee 30.00"])


@pytest.mark.parametrize("day,time", [(TUE, "09:00"), (TUE, "09:05"), (WED, "08:00")])
def test_cannot_cancel_once_started(clinic, day, time):
    clinic("book", "P1", TUE, "09:00")
    assert clinic("cancel", "A1", day, time) == (2, [])


def test_cancel_frees_the_slot(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "08:00")
    assert clinic("book", "P2", TUE, "09:00") == (0, ["booked A2"])
    assert clinic("schedule", TUE) == (0, ["09:00 | A2 | P2 | booked"])


def test_may_book_again_that_day(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "08:00")
    assert clinic("book", "P1", TUE, "10:00") == (0, ["booked A2"])


def test_waiting_patient_cannot_cancel(clinic):
    clinic("book", "P1", MON, "09:00")
    clinic("checkin", "A1", "08:40")
    assert clinic("cancel", "A1", MON, "08:41") == (2, [])


def test_cancel_twice_or_unknown(clinic):
    clinic("book", "P1", TUE, "09:00")
    clinic("cancel", "A1", MON, "08:00")
    assert clinic("cancel", "A1", MON, "08:05") == (2, [])
    assert clinic("cancel", "A7", MON, "08:05") == (2, [])


def test_bad_moment(clinic):
    clinic("book", "P1", TUE, "09:00")
    assert clinic("cancel", "A1", "2026-03-32", "08:00") == (2, [])
    assert clinic("cancel", "A1", MON, "8am") == (2, [])
