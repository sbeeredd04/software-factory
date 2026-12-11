"""F10: customer view."""
import pytest

pytestmark = pytest.mark.feature("F10")


@pytest.fixture
def sold(shop):
    shop("sell", "B7", "BL2", "ann", "--on", "2026-03-15")
    shop("sell", "A2", "KX1", "ann", "--on", "2026-03-15")
    shop("sell", "C1", "KX1", "bob", "--on", "2026-03-15")
    return shop


def test_units_by_serial(sold):
    assert sold("customer", "ann", "--on", "2026-04-01") == (0, [
        "A2 | KX1 | covered | 0 tickets", "B7 | BL2 | covered | 0 tickets"])


def test_coverage_on_the_day(sold):
    assert sold("customer", "ann", "--on", "2026-09-15") == (0, [
        "A2 | KX1 | covered | 0 tickets", "B7 | BL2 | not covered | 0 tickets"])
    assert sold("customer", "ann", "--on", "2026-03-14") == (0, [
        "A2 | KX1 | not covered | 0 tickets", "B7 | BL2 | not covered | 0 tickets"])


def test_counts_every_ticket(sold):
    sold("open", "A2", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        sold("move", "T1", status, "--on", "2026-04-02")
    sold("open", "A2", "--on", "2026-05-01")
    sold("open", "C1", "--on", "2026-05-01")
    assert sold("customer", "ann", "--on", "2026-05-02") == (0, [
        "A2 | KX1 | covered | 2 tickets", "B7 | BL2 | covered | 0 tickets"])


def test_unknown_customer_refused(sold):
    assert sold("customer", "zed", "--on", "2026-04-01") == (2, [])


def test_cancelled_tickets_not_counted(sold):
    sold("open", "A2", "--on", "2026-04-01")
    sold("move", "T1", "cancelled", "--on", "2026-04-01")
    sold("open", "A2", "--on", "2026-04-02")
    assert sold("customer", "ann", "--on", "2026-04-03") == (0, [
        "A2 | KX1 | covered | 1 tickets", "B7 | BL2 | covered | 0 tickets"])


def test_extended_unit_shows_covered(sold):
    sold("extend", "B7", "3", "--on", "2026-09-01")
    assert sold("customer", "ann", "--on", "2026-12-14") == (0, [
        "A2 | KX1 | covered | 0 tickets", "B7 | BL2 | covered | 0 tickets"])
