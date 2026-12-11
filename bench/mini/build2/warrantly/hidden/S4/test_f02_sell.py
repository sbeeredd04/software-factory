"""F2: selling a unit and its coverage window."""
import json

import pytest

pytestmark = pytest.mark.feature("F2")


def test_sell_shows_last_covered_day(shop):
    assert shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15") == (0, ["S1 covered until 2027-03-14"])


def test_month_end_clamps_to_last_day(shop):
    assert shop("sell", "S1", "TS3", "ann", "--on", "2026-01-31") == (0, ["S1 covered until 2026-02-28"])
    assert shop("sell", "S2", "BL2", "ann", "--on", "2026-08-31") == (0, ["S2 covered until 2027-02-28"])


def test_leap_year_february(shop):
    assert shop("sell", "S1", "TS3", "ann", "--on", "2028-01-30") == (0, ["S1 covered until 2028-02-29"])
    assert shop("sell", "S2", "TS3", "ann", "--on", "2028-01-29") == (0, ["S2 covered until 2028-02-28"])


def test_window_crossing_year_end(shop):
    assert shop("sell", "S1", "BL2", "ann", "--on", "2026-12-01") == (0, ["S1 covered until 2027-05-31"])


def test_unknown_model_refused(shop):
    assert shop("sell", "S1", "NOPE", "ann", "--on", "2026-03-15") == (2, [])


def test_duplicate_serial_refused(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    assert shop("sell", "S1", "BL2", "bob", "--on", "2026-03-16") == (2, [])


def test_blank_customer_refused(shop):
    assert shop("sell", "S1", "KX1", " ", "--on", "2026-03-15") == (2, [])


def test_bad_day_refused(shop):
    assert shop("sell", "S1", "KX1", "ann", "--on", "2026-02-30") == (2, [])


def test_failed_command_leaves_file_untouched(shop):
    before = shop.db.read_text()
    shop("sell", "S1", "NOPE", "ann", "--on", "2026-03-15")
    assert shop.db.read_text() == before


def test_units_kept_in_file_shape(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    data = shop.data()
    assert data["format"] == 2
    assert [{k: u[k] for k in ("serial", "model", "customer", "sold")} for u in data["units"]] == [
        {"serial": "S1", "model": "KX1", "customer": {"id": "ann", "region": "US"}, "sold": "2026-03-15"}]


def test_sales_system_file_is_read(wl):
    wl.db.write_text(json.dumps({
        "models": [{"model": "KX1", "name": "Kettle X1", "months": 12}],
        "units": [{"serial": "S9", "model": "KX1", "customer": "bob", "sold": "2026-05-31"}],
    }))
    assert wl("sell", "S10", "KX1", "bob", "--on", "2026-06-01") == (0, ["S10 covered until 2027-05-31"])
    assert wl("sell", "S9", "KX1", "bob", "--on", "2026-06-01") == (2, [])
