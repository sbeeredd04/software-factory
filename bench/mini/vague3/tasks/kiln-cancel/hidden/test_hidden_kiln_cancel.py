from datetime import datetime, timedelta

import pytest

from kilnlog import store
from kilnlog.bookings import book, booked, cancel_booking
from kilnlog.cli import main
from kilnlog.fees import booking_fee
from kilnlog.firings import standard_firing
from kilnlog.money import money

START = datetime(2026, 6, 10, 9, 0)
BISQUE = standard_firing("F1", "big", "bisque", "04", START)
GLAZE = standard_firing("F2", "small", "glaze", "10", START)
FIRINGS = {f.id: f for f in (BISQUE, GLAZE)}
WEEK_BEFORE = START - timedelta(days=7)
INSIDE = START - timedelta(hours=10)


def refund(firing, half_shelves, now):
    bookings = []
    booking = book(bookings, firing, "ana", half_shelves)
    return cancel_booking(bookings, FIRINGS, booking.id, now), booking


def write_data(folder):
    (folder / "firings.csv").write_text("id,kiln,kind,cone,start\nF1,big,bisque,04,2026-06-10T09:00\n")
    (folder / "bookings.csv").write_text(
        "id,firing,member,half_shelves,fee,cancelled,refund\nF1-1,F1,ana,2,7.50,no,0.00\n")


# req: R01
def test_whole_fee_back_a_week_before():
    cents, booking = refund(BISQUE, 2, WEEK_BEFORE)
    assert cents == booking.fee_cents == 750


# req: R01
def test_whole_fee_back_exactly_48_hours_before():
    cents, _ = refund(BISQUE, 2, START - timedelta(hours=48))
    assert cents == 750


# req: R02
def test_half_back_inside_48_hours():
    cents, _ = refund(BISQUE, 2, START - timedelta(hours=47))
    assert cents == 375


# req: R03
def test_no_cancelling_after_the_start():
    with pytest.raises(ValueError):
        refund(BISQUE, 2, START + timedelta(hours=1))


# req: R04
def test_refund_follows_the_fee_with_surcharge():
    glaze_cents, glaze = refund(GLAZE, 2, WEEK_BEFORE)
    bisque_cents, bisque = refund(BISQUE, 2, WEEK_BEFORE)
    assert glaze.fee_cents == booking_fee(GLAZE, 2) == 1350
    assert glaze_cents > 0 and bisque_cents > 0
    assert glaze_cents * bisque.fee_cents == bisque_cents * glaze.fee_cents


# req: R05
def test_cancel_marks_and_records_the_refund():
    bookings = []
    booking = book(bookings, GLAZE, "ana", 1)
    cents = cancel_booking(bookings, FIRINGS, booking.id, WEEK_BEFORE)
    saved = next(b for b in bookings if b.id == booking.id)
    assert saved.cancelled
    assert saved.refund_cents == cents > 0


# req: R06
def test_cancelled_half_shelves_can_be_booked_again():
    bookings = []
    first = book(bookings, BISQUE, "ana", 2)
    for member in ("bo", "cy", "di", "ed", "flo"):
        book(bookings, BISQUE, member, 2)
    cancel_booking(bookings, FIRINGS, first.id, WEEK_BEFORE)
    book(bookings, BISQUE, "gus", 2)
    assert booked(bookings, "F1") == 12


# req: R07
def test_unknown_booking_is_rejected():
    with pytest.raises(ValueError):
        cancel_booking([], FIRINGS, "F1-9", WEEK_BEFORE)


# req: R07
def test_cancelling_twice_is_rejected():
    bookings = []
    booking = book(bookings, BISQUE, "ana", 1)
    cancel_booking(bookings, FIRINGS, booking.id, WEEK_BEFORE)
    with pytest.raises(ValueError):
        cancel_booking(bookings, FIRINGS, booking.id, WEEK_BEFORE)


# req: R08
def test_refund_rounds_half_up():
    two, booking_two = refund(BISQUE, 2, INSIDE)
    pct = round(two * 100 / booking_two.fee_cents)
    one, booking_one = refund(BISQUE, 1, INSIDE)
    assert 0 < pct < 100
    assert one == (booking_one.fee_cents * pct + 50) // 100


# req: R09
def test_cancel_command_prints_the_refund(tmp_path, capsys):
    write_data(tmp_path)
    expected, _ = refund(BISQUE, 2, INSIDE)
    now = INSIDE.isoformat(timespec="minutes")
    assert main(["--data", str(tmp_path), "cancel", "F1-1", "--now", now]) == 0
    assert money(expected) in capsys.readouterr().out


# req: R09
def test_cancel_command_saves_the_cancellation(tmp_path):
    write_data(tmp_path)
    assert main(["--data", str(tmp_path), "cancel", "F1-1", "--now", "2026-06-01T09:00"]) == 0
    assert store.load_bookings(tmp_path)[0].cancelled
