"""F9: escalations."""
import pytest

pytestmark = pytest.mark.feature("F9")


@pytest.fixture
def sold(shop):
    for n in range(1, 11):
        shop("sell", f"U{n}", "KX1", "ann", "--on", "2026-01-01")
    return shop


def test_none(sold):
    assert sold("escalations", "--on", "2026-04-01") == (0, ["no escalations"])


def test_seven_days_is_fine_eight_is_not(sold):
    sold("open", "U1", "--on", "2026-04-01")
    assert sold("escalations", "--on", "2026-04-08") == (0, ["no escalations"])
    assert sold("escalations", "--on", "2026-04-09") == (0, ["T1 | 8 days"])


def test_diagnosed_still_counts_from_opening(sold):
    sold("open", "U1", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-07")
    assert sold("escalations", "--on", "2026-04-10") == (0, ["T1 | 9 days"])


def test_repaired_and_closed_not_listed(sold):
    sold("open", "U1", "--on", "2026-04-01")
    sold("open", "U2", "--on", "2026-04-01")
    sold("move", "T1", "diagnosed", "--on", "2026-04-02")
    sold("move", "T1", "repaired", "--on", "2026-04-02")
    for status in ("diagnosed", "repaired", "closed"):
        sold("move", "T2", status, "--on", "2026-04-02")
    assert sold("escalations", "--on", "2026-04-20") == (0, ["no escalations"])


def test_longest_first_then_ticket_number(sold):
    days = {1: "2026-03-05", 2: "2026-03-01", 3: "2026-03-08", 4: "2026-03-08", 5: "2026-03-08",
            6: "2026-03-08", 7: "2026-03-08", 8: "2026-03-08", 9: "2026-03-08", 10: "2026-03-05"}
    for n in range(1, 11):
        sold("open", f"U{n}", "--on", days[n])
    sold("move", "T3", "diagnosed", "--on", "2026-03-09")
    code, lines = sold("escalations", "--on", "2026-03-16")
    assert code == 0
    assert lines == ["T2 | 15 days", "T1 | 11 days", "T10 | 11 days", "T3 | 8 days", "T4 | 8 days",
                     "T5 | 8 days", "T6 | 8 days", "T7 | 8 days", "T8 | 8 days", "T9 | 8 days"]
