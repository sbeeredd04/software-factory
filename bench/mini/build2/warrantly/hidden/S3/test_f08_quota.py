"""F8: the free-parts allowance."""
import pytest

pytestmark = pytest.mark.feature("F8")


def diagnosed(shop, ticket, serial, day):
    shop("open", serial, "--on", day)
    shop("move", ticket, "diagnosed", "--on", day)


def close(shop, ticket, day):
    shop("move", ticket, "repaired", "--on", day)
    return shop("move", ticket, "closed", "--on", day)


@pytest.fixture
def sold(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    return shop


def test_new_unit_has_three(sold):
    assert sold("quota", "S1") == (0, ["3 free parts left"])


def test_unknown_unit_refused(sold):
    assert sold("quota", "S9") == (2, [])


def test_parts_beyond_three_are_paid(sold):
    diagnosed(sold, "T1", "S1", "2026-04-01")
    sold("use", "T1", "LID", "--qty", "4")
    assert sold("quota", "S1") == (0, ["0 free parts left"])
    assert close(sold, "T1", "2026-04-02") == (0, ["T1 closed, charge 12.50"])


def test_split_follows_order_of_recording(sold):
    diagnosed(sold, "T1", "S1", "2026-04-01")
    sold("use", "T1", "FUSE", "--qty", "2")
    sold("use", "T1", "MOTOR", "--qty", "2")
    sold("use", "T1", "FUSE")
    assert close(sold, "T1", "2026-04-02") == (0, ["T1 closed, charge 63.20"])


def test_allowance_counts_earlier_tickets(sold):
    diagnosed(sold, "T1", "S1", "2026-04-01")
    sold("use", "T1", "FUSE", "--qty", "2")
    assert close(sold, "T1", "2026-04-02") == (0, ["T1 closed, charge 0.00"])
    assert sold("quota", "S1") == (0, ["1 free parts left"])
    diagnosed(sold, "T2", "S1", "2026-05-01")
    sold("use", "T2", "LID", "--qty", "2")
    assert close(sold, "T2", "2026-05-02") == (0, ["T2 closed, charge 12.50"])


def test_allowance_is_per_unit(sold):
    sold("sell", "S2", "KX1", "ann", "--on", "2026-03-15")
    diagnosed(sold, "T1", "S1", "2026-04-01")
    sold("use", "T1", "LID", "--qty", "3")
    assert sold("quota", "S2") == (0, ["3 free parts left"])


def test_out_of_warranty_does_not_use_allowance(sold):
    sold("sell", "S2", "TS3", "bob", "--on", "2026-01-01")
    diagnosed(sold, "T1", "S2", "2026-03-01")
    sold("use", "T1", "FUSE", "--qty", "2")
    assert sold("quota", "S2") == (0, ["3 free parts left"])
    assert close(sold, "T1", "2026-03-02") == (0, ["T1 closed, charge 51.40"])


def test_cancelled_ticket_gives_parts_back(sold):
    diagnosed(sold, "T1", "S1", "2026-04-01")
    sold("use", "T1", "LID", "--qty", "2")
    assert sold("quota", "S1") == (0, ["1 free parts left"])
    sold("move", "T1", "cancelled", "--on", "2026-04-02")
    assert sold("quota", "S1") == (0, ["3 free parts left"])
