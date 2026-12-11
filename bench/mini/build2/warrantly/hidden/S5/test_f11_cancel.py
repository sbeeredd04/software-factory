"""F11: cancelling a ticket."""
import pytest

pytestmark = pytest.mark.feature("F11")


@pytest.fixture
def sold(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("sell", "S2", "TS3", "bob", "--on", "2026-01-01")
    return shop


def test_cancel_open_ticket(sold):
    sold("open", "S1", "--on", "2026-04-01")
    assert sold("move", "T1", "cancelled", "--on", "2026-04-02") == (0, ["T1 cancelled, charge 0.00"])


def test_cancel_diagnosed_in_warranty_is_free(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-01")
    sold("use", "T1", "LID", "--qty", "5")
    assert sold("move", "T1", "cancelled", "--on", "2026-04-02") == (0, ["T1 cancelled, charge 0.00"])


def test_cancel_diagnosed_out_of_warranty_pays_diagnosis(sold):
    sold("open", "S2", "--on", "2026-03-01")
    sold("move", "T1", "diagnosed", "--on", "2026-03-01")
    sold("use", "T1", "MOTOR")
    assert sold("move", "T1", "cancelled", "--on", "2026-03-02") == (0, ["T1 cancelled, charge 20.00"])


def test_cancel_open_out_of_warranty_is_free(sold):
    sold("open", "S2", "--on", "2026-03-01")
    assert sold("move", "T1", "cancelled", "--on", "2026-03-02") == (0, ["T1 cancelled, charge 0.00"])


def test_cannot_cancel_repaired_or_closed(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-01")
    sold("move", "T1", "repaired", "--on", "2026-04-01")
    assert sold("move", "T1", "cancelled", "--on", "2026-04-02") == (4, [])
    sold("move", "T1", "closed", "--on", "2026-04-02")
    assert sold("move", "T1", "cancelled", "--on", "2026-04-02") == (4, [])


def test_nothing_moves_after_cancel(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "cancelled", "--on", "2026-04-01")
    assert sold("move", "T1", "diagnosed", "--on", "2026-04-02") == (4, [])
    assert sold("use", "T1", "LID") == (4, [])


def test_cancel_before_previous_move_refused(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-03")
    assert sold("move", "T1", "cancelled", "--on", "2026-04-02") == (2, [])


def test_unit_can_open_again_after_cancel(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "cancelled", "--on", "2026-04-01")
    assert sold("open", "S1", "--on", "2026-04-02") == (0, ["T2 opened, in warranty"])


def test_cancelled_parts_return_to_allowance(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-01")
    sold("use", "T1", "LID", "--qty", "3")
    assert sold("quota", "S1") == (0, ["0 free parts left"])
    sold("move", "T1", "cancelled", "--on", "2026-04-02")
    assert sold("quota", "S1") == (0, ["3 free parts left"])
    sold("open", "S1", "--on", "2026-04-03")
    sold("move", "T2", "diagnosed", "--on", "2026-04-03")
    sold("use", "T2", "LID", "--qty", "4")
    sold("move", "T2", "repaired", "--on", "2026-04-03")
    assert sold("move", "T2", "closed", "--on", "2026-04-03") == (0, ["T2 closed, charge 12.50"])


def test_cancelled_listed_by_status(sold):
    sold("open", "S1", "--on", "2026-04-01")
    sold("move", "T1", "cancelled", "--on", "2026-04-01")
    assert sold("tickets", "--status", "cancelled") == (0, ["T1 | S1 | cancelled | 2026-04-01"])


def test_diagnosis_fee_includes_region_tax(shop):
    shop("sell", "A1", "TS3", "kim", "--on", "2023-01-01", "--region", "AU")
    shop("open", "A1", "--on", "2026-03-01")
    shop("move", "T1", "diagnosed", "--on", "2026-03-01")
    assert shop("move", "T1", "cancelled", "--on", "2026-03-02") == (0, ["T1 cancelled, charge 22.00"])


def test_cancelled_repeat_ticket_pays_no_diagnosis_fee(shop):
    shop("sell", "S2", "TS3", "bob", "--on", "2023-01-01")
    shop("open", "S2", "--on", "2026-03-01")
    for status in ("diagnosed", "repaired", "closed"):
        shop("move", "T1", status, "--on", "2026-03-01")
    shop("open", "S2", "--on", "2026-03-10")
    shop("move", "T2", "diagnosed", "--on", "2026-03-10")
    assert shop("move", "T2", "cancelled", "--on", "2026-03-11") == (0, ["T2 cancelled, charge 0.00"])
