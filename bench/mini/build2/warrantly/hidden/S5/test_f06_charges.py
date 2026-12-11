"""F6: parts and the repair charge."""
import pytest

pytestmark = pytest.mark.feature("F6")


def diagnosed(shop, opened_on, sold_on="2026-03-15", model="KX1"):
    shop("sell", "S1", model, "ann", "--on", sold_on)
    shop("open", "S1", "--on", opened_on)
    shop("move", "T1", "diagnosed", "--on", opened_on)
    return shop


def close(shop, day):
    shop("move", "T1", "repaired", "--on", day)
    return shop("move", "T1", "closed", "--on", day)


def test_add_part(wl):
    assert wl("add-part", "LID", "12.50") == (0, ["part LID added"])
    assert wl("add-part", "PIN", "3") == (0, ["part PIN added"])


@pytest.mark.parametrize("price", ["0", "-1", "1.234", "abc", "0.00"])
def test_bad_price_refused(wl, price):
    assert wl("add-part", "LID", price) == (2, [])


def test_duplicate_part_refused(shop):
    assert shop("add-part", "LID", "1.00") == (2, [])


def test_use_parts(shop):
    diagnosed(shop, "2026-04-01")
    assert shop("use", "T1", "LID", "--qty", "2") == (0, ["T1 uses 2 x LID"])
    assert shop("use", "T1", "FUSE") == (0, ["T1 uses 1 x FUSE"])


def test_use_needs_diagnosed(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("open", "S1", "--on", "2026-04-01")
    assert shop("use", "T1", "LID") == (4, [])
    shop("move", "T1", "diagnosed", "--on", "2026-04-01")
    shop("move", "T1", "repaired", "--on", "2026-04-01")
    assert shop("use", "T1", "LID") == (4, [])


def test_use_unknown_part_or_bad_qty_refused(shop):
    diagnosed(shop, "2026-04-01")
    assert shop("use", "T1", "NOPE") == (2, [])
    assert shop("use", "T1", "LID", "--qty", "0") == (2, [])
    assert shop("use", "T9", "LID") == (2, [])


def test_in_warranty_repair_is_free(shop):
    diagnosed(shop, "2026-04-01")
    shop("use", "T1", "LID", "--qty", "2")
    assert close(shop, "2026-04-02") == (0, ["T1 closed, charge 0.00"])


def test_in_warranty_parts_beyond_allowance_are_paid(shop):
    diagnosed(shop, "2026-04-01")
    shop("use", "T1", "LID", "--qty", "5")
    assert close(shop, "2026-04-02") == (0, ["T1 closed, charge 25.00"])


def test_out_of_warranty_pays_parts_and_labour(shop):
    diagnosed(shop, "2027-04-01")
    shop("use", "T1", "LID", "--qty", "2")
    shop("use", "T1", "FUSE")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 73.20"])


def test_out_of_warranty_without_parts_pays_labour(shop):
    diagnosed(shop, "2027-04-01")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 45.00"])


def test_labour_is_fifteen_percent_of_large_parts_totals(shop):
    diagnosed(shop, "2027-04-01")
    shop("use", "T1", "MOTOR", "--qty", "6")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 414.00"])


def test_labour_share_rounds_half_up(shop):
    shop("add-part", "CLIP", "3.50")
    diagnosed(shop, "2027-04-01")
    shop("use", "T1", "MOTOR", "--qty", "5")
    shop("use", "T1", "CLIP")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 349.03"])


def test_labour_minimum_still_applies(shop):
    diagnosed(shop, "2027-04-01")
    shop("use", "T1", "MOTOR", "--qty", "5")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 345.00"])


def test_repeat_ticket_pays_no_labour(shop):
    diagnosed(shop, "2027-04-01")
    shop("use", "T1", "FUSE")
    assert close(shop, "2027-04-02") == (0, ["T1 closed, charge 48.20"])
    shop("open", "S1", "--on", "2027-05-02")
    shop("move", "T2", "diagnosed", "--on", "2027-05-02")
    shop("use", "T2", "MOTOR", "--qty", "6")
    shop("move", "T2", "repaired", "--on", "2027-05-03")
    assert shop("move", "T2", "closed", "--on", "2027-05-03") == (0, ["T2 closed, charge 360.00"])


def test_repair_charge_includes_region_tax(shop):
    shop("sell", "E1", "TS3", "eve", "--on", "2023-01-01", "--region", "EU")
    shop("open", "E1", "--on", "2026-03-01")
    shop("move", "T1", "diagnosed", "--on", "2026-03-01")
    shop("use", "T1", "FUSE")
    shop("move", "T1", "repaired", "--on", "2026-03-02")
    assert shop("move", "T1", "closed", "--on", "2026-03-02") == (0, ["T1 closed, charge 57.84"])


def test_in_warranty_allowance_spans_tickets(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("open", "S1", "--on", "2026-04-01")
    shop("move", "T1", "diagnosed", "--on", "2026-04-01")
    shop("use", "T1", "LID", "--qty", "2")
    shop("move", "T1", "repaired", "--on", "2026-04-02")
    assert shop("move", "T1", "closed", "--on", "2026-04-02") == (0, ["T1 closed, charge 0.00"])
    shop("open", "S1", "--on", "2026-06-01")
    shop("move", "T2", "diagnosed", "--on", "2026-06-01")
    shop("use", "T2", "LID", "--qty", "2")
    shop("move", "T2", "repaired", "--on", "2026-06-02")
    assert shop("move", "T2", "closed", "--on", "2026-06-02") == (0, ["T2 closed, charge 12.50"])
