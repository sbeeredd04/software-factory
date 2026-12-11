"""F4: opening a repair ticket."""
import json

import pytest

pytestmark = pytest.mark.feature("F4")


@pytest.fixture
def sold(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("sell", "S2", "BL2", "bob", "--on", "2026-03-15")
    return shop


def test_open_in_warranty(sold):
    assert sold("open", "S1", "--on", "2026-04-01") == (0, ["T1 opened, in warranty"])


def test_open_on_last_covered_day_is_in_warranty(sold):
    assert sold("open", "S2", "--on", "2026-09-14") == (0, ["T1 opened, in warranty"])


def test_open_after_window_is_out_of_warranty(sold):
    assert sold("open", "S2", "--on", "2026-09-15") == (0, ["T1 opened, out of warranty"])


def test_ticket_numbers_run_across_units(sold):
    assert sold("open", "S1", "--on", "2026-04-01")[1] == ["T1 opened, in warranty"]
    assert sold("open", "S2", "--on", "2026-04-01")[1] == ["T2 opened, in warranty"]


def test_second_active_ticket_refused(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-02")
    assert sold("open", "S1", "--on", "2026-04-03") == (3, [])


def test_new_ticket_after_close(sold):
    sold("open", "S1", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        sold("move", "T1", status, "--on", "2026-04-02")
    assert sold("open", "S1", "--on", "2026-04-03") == (0, ["T2 opened, in warranty, repeat"])


def test_new_ticket_long_after_close_is_not_repeat(sold):
    sold("open", "S1", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        sold("move", "T1", status, "--on", "2026-04-02")
    assert sold("open", "S1", "--on", "2026-05-03") == (0, ["T2 opened, in warranty"])


def test_open_before_sale_refused(sold):
    assert sold("open", "S1", "--on", "2026-03-14") == (2, [])


def test_open_unknown_unit_refused(sold):
    assert sold("open", "S9", "--on", "2026-04-01") == (2, [])


def test_open_on_sales_system_file(wl):
    wl.db.write_text(json.dumps({
        "models": [{"model": "BL2", "name": "Blender 2", "months": 6}],
        "units": [{"serial": "S9", "model": "BL2", "customer": "bob", "sold": "2026-08-31"}],
    }))
    assert wl("open", "S9", "--on", "2027-02-28") == (0, ["T1 opened, in warranty"])
