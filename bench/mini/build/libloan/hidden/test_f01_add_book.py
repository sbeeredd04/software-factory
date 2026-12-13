"""F1: add books to the catalogue."""
import pytest

pytestmark = pytest.mark.feature("F1")


def test_add_book_confirms_isbn(lib):
    assert lib("add-book", "111", "Tides of Amber") == (0, ["added 111"])


def test_add_book_with_copies(lib):
    assert lib("add-book", "222", "Copper Orchard", "--copies", "3") == (0, ["added 222"])


def test_data_file_written(lib):
    lib("add-book", "111", "Tides of Amber")
    assert lib.db.exists()


def test_duplicate_isbn_refused_on_a_later_run(lib):
    lib("add-book", "111", "Tides of Amber")
    assert lib("add-book", "111", "Another Title") == (2, [])


def test_zero_copies_refused(lib):
    assert lib("add-book", "111", "Tides of Amber", "--copies", "0") == (2, [])


def test_blank_title_refused(lib):
    assert lib("add-book", "111", "   ") == (2, [])
