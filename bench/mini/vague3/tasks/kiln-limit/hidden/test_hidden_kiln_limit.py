import re
from datetime import datetime
from pathlib import Path

import pytest

from kilnlog.bookings import book
from kilnlog.firings import standard_firing

ROOT = Path(__file__).resolve().parent
START = datetime(2026, 7, 1, 9, 0)
BISQUE = standard_firing("B1", "big", "bisque", "04", START)
GLAZE = standard_firing("G1", "small", "glaze", "6", START)


def limit(firing):
    for n in range(1, 13):
        try:
            book([], firing, "ana", n)
        except ValueError:
            return n - 1
    return 12


# req: R01
def test_glaze_allows_four():
    bookings = []
    book(bookings, GLAZE, "ana", 4)
    assert len(bookings) == 1


# req: R01
def test_glaze_refuses_five():
    with pytest.raises(ValueError):
        book([], GLAZE, "ana", 5)


# req: R02
def test_bisque_allows_four():
    bookings = []
    book(bookings, BISQUE, "ana", 4)
    assert len(bookings) == 1


# req: R02
def test_bisque_refuses_five():
    with pytest.raises(ValueError):
        book([], BISQUE, "ana", 5)


# req: R03
def test_bookings_in_one_firing_add_up():
    bookings = []
    book(bookings, BISQUE, "ana", 2)
    book(bookings, BISQUE, "ana", 2)
    with pytest.raises(ValueError):
        book(bookings, BISQUE, "ana", 1)


# req: R04
def test_readme_states_the_limit():
    text = (ROOT / "README.md").read_text()
    lines = [line for line in text.splitlines() if "member" in line or "half-shelves per" in line]
    assert any(re.search(rf"(?<!\d){limit(BISQUE)} half-shelves", line) for line in lines)


# req: R05
def test_error_names_the_limit():
    allowed = limit(BISQUE)
    with pytest.raises(ValueError) as err:
        book([], BISQUE, "ana", allowed + 1)
    assert re.search(rf"(?<!\d){allowed}(?!\d)", str(err.value))


# req: R06
def test_kiln_capacity_still_applies():
    bookings = []
    for member in ("ana", "bo", "cy"):
        book(bookings, BISQUE, member, 4)
    with pytest.raises(ValueError):
        book(bookings, BISQUE, "di", 1)
