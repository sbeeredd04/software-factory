"""F2: courts."""
import pytest


@pytest.mark.feature("F2")
def test_add_court_confirms(club):
    assert club("add-court", "centre") == (0, ["added centre"])


@pytest.mark.feature("F2")
def test_courts_listed_in_text_order(club):
    for court in ("west", "centre", "east"):
        club("add-court", court)
    assert club("courts") == (0, ["centre", "east", "west"])


@pytest.mark.feature("F2")
def test_duplicate_court_refused(club):
    club("add-court", "c1")
    assert club("add-court", "c1")[0] == 2
    assert club("courts") == (0, ["c1"])


@pytest.mark.feature("F2")
@pytest.mark.parametrize("name", ["", "   "])
def test_blank_court_refused(club, name):
    assert club("add-court", name)[0] == 2
    assert club("courts") == (0, [])
