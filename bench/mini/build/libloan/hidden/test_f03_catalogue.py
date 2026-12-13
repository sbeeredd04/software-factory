"""F3: browse the catalogue."""
import pytest

pytestmark = pytest.mark.feature("F3")


def test_empty_catalogue(lib):
    assert lib("books") == (0, ["no books"])


def test_listing_ordered_by_title_ignoring_case(lib):
    lib("add-book", "111", "Tides of Amber")
    lib("add-book", "222", "copper Orchard", "--copies", "2")
    lib("add-book", "333", "Bell Harbor")
    assert lib("books") == (0, ["333 | Bell Harbor | 1/1", "222 | copper Orchard | 2/2", "111 | Tides of Amber | 1/1"])


def test_same_title_ordered_by_isbn(lib):
    lib("add-book", "900", "Quiet Weir")
    lib("add-book", "100", "Quiet Weir", "--copies", "4")
    assert lib("books") == (0, ["100 | Quiet Weir | 4/4", "900 | Quiet Weir | 1/1"])
