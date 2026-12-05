from datetime import date

from dates import parse_date


def test_iso():
    assert parse_date("2024-03-05") == date(2024, 3, 5)
