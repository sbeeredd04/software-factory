"""F17: monthly statement."""
import pytest

pytestmark = pytest.mark.feature("F17")


@pytest.fixture
def busy(shop):
    shop("sell", "U1", "KX1", "ann", "--on", "2024-01-01")
    shop("sell", "U2", "BL2", "ann", "--on", "2026-01-01")
    shop("sell", "U3", "KX1", "bob", "--on", "2024-01-01")
    for serial, ticket in (("U1", "T1"), ("U2", "T2"), ("U3", "T3")):
        shop("open", serial, "--on", "2026-04-01")
        shop("move", ticket, "diagnosed", "--on", "2026-04-01")
    shop("use", "T1", "FUSE")
    shop("move", "T1", "repaired", "--on", "2026-04-09")
    shop("move", "T1", "closed", "--on", "2026-04-09")
    shop("move", "T2", "repaired", "--on", "2026-04-09")
    shop("move", "T2", "closed", "--on", "2026-04-09")
    shop("move", "T3", "cancelled", "--on", "2026-04-09")
    shop("extend", "U2", "2", "--on", "2026-04-09")
    return shop


def test_statement_for_a_month(busy):
    assert busy("statement", "ann", "--month", "2026-04") == (0, [
        "2026-04-09 | T1 | 48.20",
        "2026-04-09 | extension U2 | 16.00",
        "total 64.20",
    ])


def test_other_customer(busy):
    assert busy("statement", "bob", "--month", "2026-04") == (0, ["2026-04-09 | T3 | 20.00", "total 20.00"])


def test_empty_month(busy):
    assert busy("statement", "ann", "--month", "2026-05") == (0, ["total 0.00"])


def test_ordering_by_day_then_tickets_then_extensions(shop):
    for n in range(1, 11):
        shop("sell", f"V{n}", "TS3", "ann", "--on", "2024-01-01")
    shop("sell", "W1", "TS3", "ann", "--on", "2026-06-10")
    shop("sell", "A1", "TS3", "ann", "--on", "2026-06-10")
    for n in range(1, 11):
        shop("open", f"V{n}", "--on", "2026-07-01")
        shop("move", f"T{n}", "diagnosed", "--on", "2026-07-01")
        shop("move", f"T{n}", "repaired", "--on", "2026-07-01")
        day = "2026-07-05" if n in (2, 10) else "2026-07-01"
        shop("move", f"T{n}", "closed", "--on", day)
    shop("extend", "W1", "1", "--on", "2026-07-05")
    shop("extend", "A1", "1", "--on", "2026-07-05")
    code, lines = shop("statement", "ann", "--month", "2026-07")
    assert code == 0
    labels = [line.split(" | ")[1] for line in lines[:-1]]
    assert labels == ["T1", "T3", "T4", "T5", "T6", "T7", "T8", "T9",
                      "T2", "T10", "extension A1", "extension W1"]
    assert lines[-1] == "total 466.00"


def test_unknown_customer_or_bad_month_refused(busy):
    assert busy("statement", "zed", "--month", "2026-04") == (2, [])
    assert busy("statement", "ann", "--month", "2026-13") == (2, [])
    assert busy("statement", "ann", "--month", "April") == (2, [])
