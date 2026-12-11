"""F13: regions, the EU minimum warranty and the format 2 data file."""
import json

import pytest

pytestmark = pytest.mark.feature("F13")


def test_eu_gets_at_least_24_months(shop):
    assert shop("sell", "E1", "KX1", "eve", "--on", "2026-03-15", "--region", "EU") == (
        0, ["E1 covered until 2028-03-14"])
    assert shop("sell", "E2", "TS3", "eve", "--on", "2026-01-31", "--region", "EU") == (
        0, ["E2 covered until 2028-01-30"])


def test_eu_longer_model_warranty_kept(shop):
    shop("add-model", "OV5", "Oven 5", "--months", "36")
    assert shop("sell", "E1", "OV5", "eve", "--on", "2026-03-15", "--region", "EU") == (
        0, ["E1 covered until 2029-03-14"])


def test_au_and_us_use_model_months(shop):
    assert shop("sell", "A1", "BL2", "kim", "--on", "2026-03-15", "--region", "AU") == (
        0, ["A1 covered until 2026-09-14"])
    assert shop("sell", "U1", "BL2", "ann", "--on", "2026-03-15", "--region", "US") == (
        0, ["U1 covered until 2026-09-14"])


def test_eu_coverage_and_tickets(shop):
    shop("sell", "E1", "BL2", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("coverage", "E1", "--on", "2027-03-14") == (0, ["covered, 366 days left"])
    assert shop("open", "E1", "--on", "2028-03-14") == (0, ["T1 opened, in warranty"])


def test_eu_extension_starts_after_24_months(shop):
    shop("sell", "E1", "BL2", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("extend", "E1", "1", "--on", "2028-03-01")[1][0].startswith("E1 covered until 2028-04-14")


def test_unknown_region_refused(shop):
    assert shop("sell", "X1", "KX1", "ann", "--on", "2026-03-15", "--region", "XX") == (2, [])


def test_customer_keeps_region(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("sell", "E2", "BL2", "eve", "--on", "2026-03-15") == (0, ["E2 covered until 2028-03-14"])
    assert shop("sell", "E3", "BL2", "eve", "--on", "2026-03-15", "--region", "US") == (2, [])
    assert shop("sell", "E4", "BL2", "eve", "--on", "2026-03-15", "--region", "EU")[0] == 0


def test_new_customer_defaults_to_us(shop):
    shop("sell", "U1", "KX1", "ann", "--on", "2026-03-15")
    assert shop("sell", "U2", "KX1", "ann", "--on", "2026-03-15", "--region", "EU") == (2, [])


def test_file_written_in_format_2(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2026-03-15", "--region", "EU")
    data = shop.data()
    assert data["format"] == 2
    assert data["units"][0]["customer"] == {"id": "eve", "region": "EU"}


OLD_FILE = {
    "models": [{"model": "KX1", "name": "Kettle X1", "months": 12},
               {"model": "TS3", "name": "Toaster 3", "months": 1}],
    "units": [{"serial": "S9", "model": "KX1", "customer": "bob", "sold": "2026-03-15"},
              {"serial": "S8", "model": "TS3", "customer": "ann", "sold": "2026-01-31"}],
}


def test_old_file_still_loads_as_us(wl):
    wl.db.write_text(json.dumps(OLD_FILE))
    assert wl("coverage", "S9", "--on", "2027-03-14") == (0, ["covered, 0 days left"])
    assert wl("customer", "ann", "--on", "2026-02-28") == (0, ["S8 | TS3 | covered | 0 tickets"])
    assert wl("open", "S8", "--on", "2026-03-01") == (0, ["T1 opened, out of warranty"])


def test_old_file_upgraded_on_first_change(wl):
    wl.db.write_text(json.dumps(OLD_FILE))
    assert wl("sell", "S7", "KX1", "bob", "--on", "2026-04-01") == (0, ["S7 covered until 2027-03-31"])
    data = wl.data()
    assert data["format"] == 2
    customers = {u["serial"]: u["customer"] for u in data["units"]}
    assert customers == {"S9": {"id": "bob", "region": "US"}, "S8": {"id": "ann", "region": "US"},
                         "S7": {"id": "bob", "region": "US"}}
    assert wl("sell", "S6", "KX1", "bob", "--on", "2026-04-01", "--region", "EU") == (2, [])


def test_old_file_untouched_by_reads(wl):
    wl.db.write_text(json.dumps(OLD_FILE))
    before = wl.db.read_text()
    wl("coverage", "S9", "--on", "2026-04-01")
    wl("sell", "S9", "KX1", "bob", "--on", "2026-04-01")
    assert wl.db.read_text() == before


def test_format_2_file_from_sales_system(wl):
    wl.db.write_text(json.dumps({
        "format": 2,
        "models": [{"model": "KX1", "name": "Kettle X1", "months": 12}],
        "units": [{"serial": "E9", "model": "KX1", "customer": {"id": "eve", "region": "EU"},
                   "sold": "2026-03-15"}],
    }))
    assert wl("coverage", "E9", "--on", "2028-03-14") == (0, ["covered, 0 days left"])
    assert wl("sell", "E8", "KX1", "eve", "--on", "2026-03-15") == (0, ["E8 covered until 2028-03-14"])


def test_old_file_units_get_tickets_after_upgrade(wl):
    wl.db.write_text(json.dumps(OLD_FILE))
    assert wl("add-part", "LID", "12.50") == (0, ["part LID added"])
    assert wl.data()["format"] == 2
    assert wl("open", "S9", "--on", "2026-05-01") == (0, ["T1 opened, in warranty"])
    wl("move", "T1", "diagnosed", "--on", "2026-05-01")
    assert wl("use", "T1", "LID", "--qty", "4") == (0, ["T1 uses 4 x LID"])
    assert wl("regions", "--on", "2026-05-01") == (0, ["US | 2 units | 1 covered | 1 active tickets"])
    wl("move", "T1", "repaired", "--on", "2026-05-02")
    assert wl("move", "T1", "closed", "--on", "2026-05-02") == (0, ["T1 closed, charge 12.50"])
    assert wl("quota", "S9") == (0, ["0 free parts left"])
    assert wl("customer", "bob", "--on", "2026-05-02") == (0, ["S9 | KX1 | covered | 1 tickets"])
    assert wl("regions", "--on", "2026-05-02") == (0, ["US | 2 units | 1 covered | 0 active tickets"])


def test_eu_extension_window_counts_from_eu_end(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("extend", "E1", "1", "--on", "2027-03-01") == (4, [])
    assert shop("extend", "E1", "1", "--on", "2027-12-20") == (0, ["E1 covered until 2028-04-14, paid 9.60"])


def test_eu_minimum_is_not_extended_coverage(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2026-03-15", "--region", "EU")
    assert shop("coverage", "E1", "--on", "2027-06-01") == (0, ["covered, 287 days left"])
    shop("extend", "E1", "1", "--on", "2027-12-20")
    assert shop("coverage", "E1", "--on", "2028-03-14") == (0, ["covered, 31 days left"])
    assert shop("coverage", "E1", "--on", "2028-03-20") == (0, ["covered (extended), 25 days left"])
