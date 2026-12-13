"""F3: checking coverage."""
import json

import pytest

pytestmark = pytest.mark.feature("F3")


@pytest.fixture
def sold(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    return shop


def test_days_left_on_sale_day(sold):
    assert sold("coverage", "S1", "--on", "2026-03-15") == (0, ["covered, 364 days left"])


def test_last_covered_day_has_zero_left(sold):
    assert sold("coverage", "S1", "--on", "2027-03-14") == (0, ["covered, 0 days left"])


def test_day_after_window_not_covered(sold):
    assert sold("coverage", "S1", "--on", "2027-03-15") == (0, ["not covered"])


def test_day_before_sale_refused(sold):
    assert sold("coverage", "S1", "--on", "2026-03-14") == (2, [])


def test_unknown_unit_refused(sold):
    assert sold("coverage", "S2", "--on", "2026-03-15") == (2, [])


def test_coverage_from_sales_system_file(wl):
    wl.db.write_text(json.dumps({
        "models": [{"model": "TS3", "name": "Toaster 3", "months": 1}],
        "units": [{"serial": "S9", "model": "TS3", "customer": "bob", "sold": "2026-01-31"}],
    }))
    assert wl("coverage", "S9", "--on", "2026-02-27") == (0, ["covered, 1 days left"])
    assert wl("coverage", "S9", "--on", "2026-03-01") == (0, ["not covered"])


def test_extended_days_are_labelled(sold):
    sold("extend", "S1", "6", "--on", "2027-01-10")
    assert sold("coverage", "S1", "--on", "2027-03-14") == (0, ["covered, 184 days left"])
    assert sold("coverage", "S1", "--on", "2027-03-15") == (0, ["covered (extended), 183 days left"])
    assert sold("coverage", "S1", "--on", "2027-09-14") == (0, ["covered (extended), 0 days left"])
    assert sold("coverage", "S1", "--on", "2027-09-15") == (0, ["not covered"])


def test_eu_minimum_is_not_an_extension(shop):
    shop("sell", "E1", "BL2", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("coverage", "E1", "--on", "2027-01-01") == (0, ["covered, 438 days left"])
