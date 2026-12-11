from datetime import datetime
from pathlib import Path

import pytest

from kilnlog import store
from kilnlog.bookings import book, booked
from kilnlog.cli import main
from kilnlog.fees import booking_fee
from kilnlog.firings import standard_firing

START = datetime(2026, 6, 8, 8, 0)
BISQUE = standard_firing("B1", "big", "bisque", "04", START)
DATA = Path(__file__).resolve().parent.parent / "data"


def test_fees():
    assert booking_fee(BISQUE, 2) == 750
    assert booking_fee(standard_firing("G2", "small", "glaze", "10", START), 1) == 675


def test_book_and_count():
    bookings = []
    first = book(bookings, BISQUE, "ana", 2)
    book(bookings, BISQUE, "bo", 1)
    assert first.id == "B1-1" and first.fee_cents == 750
    assert booked(bookings, "B1") == 3


def test_member_limit():
    with pytest.raises(ValueError):
        book([], BISQUE, "ana", 5)


def test_kiln_holds_twelve():
    bookings = []
    for member in ("ana", "bo", "cy", "di", "ed", "flo"):
        book(bookings, BISQUE, member, 2)
    with pytest.raises(ValueError):
        book(bookings, BISQUE, "gus", 1)


def test_sample_data_round_trip(tmp_path):
    bookings = store.load_bookings(DATA)
    assert [b.fee_cents for b in bookings] == [750, 525, 1350]
    (tmp_path / "firings.csv").write_text((DATA / "firings.csv").read_text())
    store.save_bookings(tmp_path, bookings)
    assert store.load_bookings(tmp_path) == bookings


def test_fee_and_book_commands(tmp_path, capsys):
    for name in ("firings.csv", "bookings.csv"):
        (tmp_path / name).write_text((DATA / name).read_text())
    assert main(["--data", str(tmp_path), "fee", "G2", "2"]) == 0
    assert main(["--data", str(tmp_path), "book", "B1", "bo", "1"]) == 0
    out = capsys.readouterr().out
    assert "13.50" in out and "booked B1-2" in out


def test_schedule_command_lists_bisque(tmp_path, capsys):
    (tmp_path / "firings.csv").write_text("id,kiln,kind,cone,start\nB1,big,bisque,04,2026-06-08T08:00\n")
    assert main(["--data", str(tmp_path), "schedule"]) == 0
    assert "2026-06-08 08:00 -> 2026-06-08 18:29" in capsys.readouterr().out
