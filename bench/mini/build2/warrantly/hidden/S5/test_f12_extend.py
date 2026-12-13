"""F12: extended warranty."""
import pytest

pytestmark = pytest.mark.feature("F12")


@pytest.fixture
def sold(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    return shop


def test_extend_six_months(sold):
    assert sold("extend", "S1", "6", "--on", "2027-01-10") == (0, ["S1 covered until 2027-09-14, paid 48.00"])
    assert sold("coverage", "S1", "--on", "2027-09-14") == (0, ["covered (extended), 0 days left"])
    assert sold("coverage", "S1", "--on", "2027-09-15") == (0, ["not covered"])


def test_extension_window_clamps_to_month_end(shop):
    shop("sell", "S2", "TS3", "bob", "--on", "2025-12-31")
    assert shop("extend", "S2", "1", "--on", "2026-01-20") == (0, ["S2 covered until 2026-02-28, paid 8.00"])


def test_extensions_stack(sold):
    sold("extend", "S1", "6", "--on", "2027-01-10")
    assert sold("extend", "S1", "12", "--on", "2027-08-01") == (0, ["S1 covered until 2028-09-14, paid 96.00"])


def test_last_covered_day_still_allowed(sold):
    assert sold("extend", "S1", "1", "--on", "2027-03-14") == (0, ["S1 covered until 2027-04-14, paid 8.00"])


def test_not_covered_refused(sold):
    assert sold("extend", "S1", "6", "--on", "2027-03-15") == (4, [])


@pytest.mark.parametrize("months", ["0", "25", "x"])
def test_bad_months_refused(sold, months):
    assert sold("extend", "S1", months, "--on", "2027-01-10") == (2, [])


def test_unknown_unit_or_day_before_sale_refused(sold):
    assert sold("extend", "S9", "6", "--on", "2027-01-10") == (2, [])
    assert sold("extend", "S1", "6", "--on", "2026-03-14") == (2, [])


def test_ticket_in_extension(sold):
    sold("extend", "S1", "6", "--on", "2027-01-10")
    assert sold("open", "S1", "--on", "2027-03-15") == (0, ["T1 opened, in extension"])


def test_ticket_before_original_end_stays_in_warranty(sold):
    sold("extend", "S1", "6", "--on", "2027-01-10")
    assert sold("open", "S1", "--on", "2027-03-14") == (0, ["T1 opened, in warranty"])


def test_extension_pays_parts_not_labour_and_keeps_allowance(sold):
    sold("extend", "S1", "6", "--on", "2027-01-10")
    sold("open", "S1", "--on", "2027-04-01")
    sold("move", "T1", "diagnosed", "--on", "2027-04-01")
    sold("use", "T1", "LID")
    sold("use", "T1", "FUSE", "--qty", "2")
    assert sold("quota", "S1") == (0, ["3 free parts left"])
    sold("move", "T1", "repaired", "--on", "2027-04-02")
    assert sold("move", "T1", "closed", "--on", "2027-04-02") == (0, ["T1 closed, charge 18.90"])


def test_after_extension_ends_out_of_warranty(sold):
    sold("extend", "S1", "1", "--on", "2027-01-10")
    assert sold("open", "S1", "--on", "2027-04-15") == (0, ["T1 opened, out of warranty"])


def test_too_early_refused(sold):
    assert sold("extend", "S1", "6", "--on", "2026-12-14") == (4, [])
    assert sold("extend", "S1", "6", "--on", "2026-12-15") == (0, ["S1 covered until 2027-09-14, paid 48.00"])


def test_at_most_24_months_in_total(sold):
    sold("extend", "S1", "12", "--on", "2027-03-01")
    sold("extend", "S1", "10", "--on", "2028-03-01")
    assert sold("extend", "S1", "3", "--on", "2029-01-01") == (4, [])
    assert sold("extend", "S1", "2", "--on", "2029-01-01") == (0, ["S1 covered until 2029-03-14, paid 16.00"])
    assert sold("extend", "S1", "1", "--on", "2029-03-01") == (4, [])


def test_extension_price_includes_region_tax(shop):
    shop("sell", "A1", "BL2", "kim", "--on", "2026-03-15", "--region", "AU")
    assert shop("extend", "A1", "6", "--on", "2026-09-01") == (0, ["A1 covered until 2027-03-14, paid 52.80"])
