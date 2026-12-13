import pytest

from ferryfare.fares import (
    MAX_PARTY, passenger_kind, percent_of, quote, single_fare,
)


def test_percent_rounds_half_up():
    assert percent_of(5, 50) == 3
    assert percent_of(1650, 10) == 165


def test_adult_fare_one_zone():
    assert single_fare("adult", 1) == 550


def test_child_fare_half():
    assert single_fare("child", 2) == 450


def test_senior_fare():
    assert single_fare("senior", 1) == 330


def test_infant_free():
    assert single_fare("infant", 4) == 0


def test_passenger_kind():
    assert passenger_kind(0) == "infant"
    assert passenger_kind(7) == "child"
    assert passenger_kind(30) == "adult"
    assert passenger_kind(80) == "senior"


def test_quote_lines_and_total():
    q = quote("HAV", "TAR", ["adult", "adult", "child"])
    assert [line.label for line in q.lines] == ["2 x adult", "1 x child (50% off)"]
    assert q.total_cents == 2250


def test_return_trip():
    q = quote("HAV", "GUL", ["adult"], return_trip=True)
    assert q.lines[-1].label == "return trip"
    assert q.total_cents == 550 + 440


def test_card_discount():
    q = quote("HAV", "GUL", ["adult", "adult"], card=True)
    assert q.lines[-1].label == "islander card"
    assert q.lines[-1].cents == -110
    assert q.total_cents == 990


def test_party_limit():
    with pytest.raises(ValueError):
        quote("HAV", "GUL", ["adult"] * (MAX_PARTY + 1))


def test_empty_party():
    with pytest.raises(ValueError):
        quote("HAV", "GUL", [])
