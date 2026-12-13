"""Money, days and identifiers."""
from fractions import Fraction

import pytest

from lockbay.core import dates, ids, money
from lockbay.core.errors import BadInput

pytestmark = pytest.mark.feature("S05")


@pytest.mark.parametrize("text,cents", [("12", 1200), ("12.5", 1250), ("12.50", 1250), ("0.01", 1), (" 7 ", 700)])
def test_parse_amount(text, cents):
    assert money.parse_amount(text) == cents


@pytest.mark.parametrize("text", ["", "1.234", "-1", "1,000", "abc", "0"])
def test_parse_amount_refuses(text):
    with pytest.raises(BadInput):
        money.parse_amount(text)


@pytest.mark.parametrize("cents,text", [(0, "0.00"), (5, "0.05"), (1250, "12.50"), (-425, "-4.25"), (123456, "1234.56")])
def test_fmt(cents, text):
    assert money.fmt(cents) == text


def test_round_half_up():
    assert [money.round_half_up(Fraction(n, 2)) for n in (1, 3, 5)] == [1, 2, 3]


def test_percent_of_rounds_half_up():
    assert money.percent_of(1005, 10) == 101


def test_prorate():
    assert money.prorate(4500, 27, 31) == 3919


def test_add_months_clamps():
    assert dates.add_months(dates.parse_day("2026-01-31"), 1).isoformat() == "2026-02-28"


def test_first_on_or_after():
    assert dates.first_on_or_after(dates.parse_day("2026-03-02")).isoformat() == "2026-04-01"


def test_unit_id_upper():
    assert ids.unit_id(" b104 ") == "B104"
