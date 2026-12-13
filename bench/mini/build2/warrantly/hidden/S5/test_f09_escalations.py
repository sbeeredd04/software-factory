"""F9: escalations, counted from the last move."""
import pytest

pytestmark = pytest.mark.feature("F9")


@pytest.fixture
def sold(shop):
    for n in range(1, 11):
        shop("sell", f"U{n}", "KX1", "ann", "--on", "2026-01-01")
    return shop


def test_none(sold):
    assert sold("escalations", "--on", "2026-04-01") == (0, ["no escalations"])


def test_open_five_days_is_fine_six_is_not(sold):
    sold("open", "U1", "--on", "2026-04-01")
    assert sold("escalations", "--on", "2026-04-06") == (0, ["no escalations"])
    assert sold("escalations", "--on", "2026-04-07") == (0, ["T1 | 6 days"])


def test_diagnosed_counts_from_the_move(sold):
    sold("open", "U1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-05")
    assert sold("escalations", "--on", "2026-04-10") == (0, ["no escalations"])
    assert sold("escalations", "--on", "2026-04-11") == (0, ["T1 | 6 days"])


def test_repaired_waits_three_days(sold):
    sold("open", "U1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-02")
    sold("move", "T1", "repaired", "--on", "2026-04-11")
    assert sold("escalations", "--on", "2026-04-14") == (0, ["no escalations"])
    assert sold("escalations", "--on", "2026-04-15") == (0, ["T1 | 4 days"])


def test_closed_and_cancelled_not_listed(sold):
    sold("open", "U1", "--on", "2026-04-01")
    sold("open", "U2", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        sold("move", "T1", status, "--on", "2026-04-02")
    sold("move", "T2", "cancelled", "--on", "2026-04-02")
    assert sold("escalations", "--on", "2026-04-20") == (0, ["no escalations"])


def test_longest_first_then_ticket_number(sold):
    days = {1: "2026-03-05", 2: "2026-03-01", 3: "2026-03-08", 4: "2026-03-08", 5: "2026-03-08",
            6: "2026-03-08", 7: "2026-03-08", 8: "2026-03-08", 9: "2026-03-08", 10: "2026-03-05"}
    for n in range(1, 11):
        sold("open", f"U{n}", "--on", days[n])
    sold("move", "T3", "diagnosed", "--on", "2026-03-10")
    sold("move", "T4", "diagnosed", "--on", "2026-03-10")
    sold("move", "T4", "repaired", "--on", "2026-03-11")
    code, lines = sold("escalations", "--on", "2026-03-16")
    assert code == 0
    assert lines == ["T2 | 15 days", "T1 | 11 days", "T10 | 11 days", "T5 | 8 days", "T6 | 8 days",
                     "T7 | 8 days", "T8 | 8 days", "T9 | 8 days", "T3 | 6 days", "T4 | 5 days"]


def test_au_open_and_diagnosed_escalate_after_three_days(shop):
    shop("sell", "A1", "KX1", "kim", "--on", "2026-01-01", "--region", "AU")
    shop("sell", "A2", "KX1", "kim", "--on", "2026-01-01")
    shop("open", "A1", "--on", "2026-04-01")
    shop("open", "A2", "--on", "2026-04-01")
    shop("move", "T2", "diagnosed", "--on", "2026-04-02")
    assert shop("escalations", "--on", "2026-04-04") == (0, ["no escalations"])
    assert shop("escalations", "--on", "2026-04-05") == (0, ["T1 | 4 days"])
    assert shop("escalations", "--on", "2026-04-06") == (0, ["T1 | 5 days", "T2 | 4 days"])


def test_au_repaired_unchanged(shop):
    shop("sell", "A1", "KX1", "kim", "--on", "2026-01-01", "--region", "AU")
    shop("open", "A1", "--on", "2026-04-01")
    shop("move", "T1", "diagnosed", "--on", "2026-04-01")
    shop("move", "T1", "repaired", "--on", "2026-04-01")
    assert shop("escalations", "--on", "2026-04-04") == (0, ["no escalations"])
    assert shop("escalations", "--on", "2026-04-05") == (0, ["T1 | 4 days"])


def test_eu_keeps_five_days(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2026-01-01", "--region", "EU")
    shop("open", "E1", "--on", "2026-04-01")
    assert shop("escalations", "--on", "2026-04-06") == (0, ["no escalations"])


def test_repeat_escalates_after_two_days_in_any_region(shop):
    shop("sell", "A1", "KX1", "kim", "--on", "2026-01-01", "--region", "AU")
    shop("open", "A1", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        shop("move", "T1", status, "--on", "2026-04-01")
    shop("open", "A1", "--on", "2026-04-10")
    assert shop("escalations", "--on", "2026-04-12") == (0, ["no escalations"])
    assert shop("escalations", "--on", "2026-04-13") == (0, ["T2 | 3 days"])
    shop("move", "T2", "diagnosed", "--on", "2026-04-13")
    shop("move", "T2", "repaired", "--on", "2026-04-13")
    assert shop("escalations", "--on", "2026-04-16") == (0, ["no escalations"])
    assert shop("escalations", "--on", "2026-04-17") == (0, ["T2 | 4 days"])
