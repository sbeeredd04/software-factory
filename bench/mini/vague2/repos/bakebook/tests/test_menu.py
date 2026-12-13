import pytest

from bakebook.menu import get_item, parse_items


def test_get_item_any_case():
    assert get_item("croi").name == "Croissant"


def test_parse_items_adds_repeats():
    assert parse_items(["CROI=4", "sour=1", "CROI=2"]) == {"CROI": 6, "SOUR": 1}


def test_parse_items_rejects_zero():
    with pytest.raises(ValueError):
        parse_items(["CROI=0"])
