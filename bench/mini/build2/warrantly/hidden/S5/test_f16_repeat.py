"""F16: repeat repairs."""
import pytest

pytestmark = pytest.mark.feature("F16")


def cycle(shop, ticket, day, parts=()):
    shop("move", ticket, "diagnosed", "--on", day)
    for part in parts:
        shop("use", ticket, part)
    shop("move", ticket, "repaired", "--on", day)
    return shop("move", ticket, "closed", "--on", day)


@pytest.fixture
def old(shop):
    """S1 sold long ago (out of warranty), first ticket T1 closed on 2026-04-02."""
    shop("sell", "S1", "KX1", "ann", "--on", "2024-01-01")
    shop("open", "S1", "--on", "2026-04-01")
    cycle(shop, "T1", "2026-04-02")
    return shop


def test_thirty_days_is_repeat(old):
    assert old("open", "S1", "--on", "2026-05-02") == (0, ["T2 opened, out of warranty, repeat"])


def test_thirty_one_days_is_not(old):
    assert old("open", "S1", "--on", "2026-05-03") == (0, ["T2 opened, out of warranty"])


def test_same_day_is_repeat(old):
    assert old("open", "S1", "--on", "2026-04-02") == (0, ["T2 opened, out of warranty, repeat"])


def test_cancelled_ticket_does_not_make_repeat(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2024-01-01")
    shop("open", "S1", "--on", "2026-04-01")
    shop("move", "T1", "cancelled", "--on", "2026-04-01")
    assert shop("open", "S1", "--on", "2026-04-02") == (0, ["T2 opened, out of warranty"])


def test_other_units_do_not_count(old):
    old("sell", "S2", "KX1", "ann", "--on", "2024-01-01")
    assert old("open", "S2", "--on", "2026-04-03") == (0, ["T2 opened, out of warranty"])


def test_repeat_pays_parts_only(old):
    old("open", "S1", "--on", "2026-04-20")
    assert cycle(old, "T2", "2026-04-21", ["LID", "FUSE"]) == (0, ["T2 closed, charge 15.70"])


def test_repeat_pays_parts_plus_tax(shop):
    shop("sell", "E1", "KX1", "eve", "--on", "2023-01-01", "--region", "EU")
    shop("open", "E1", "--on", "2026-04-01")
    assert cycle(shop, "T1", "2026-04-01") == (0, ["T1 closed, charge 54.00"])
    shop("open", "E1", "--on", "2026-04-05")
    assert cycle(shop, "T2", "2026-04-06", ["LID"]) == (0, ["T2 closed, charge 15.00"])


def test_cancelled_repeat_pays_no_diagnosis_fee(old):
    old("open", "S1", "--on", "2026-04-20")
    old("move", "T2", "diagnosed", "--on", "2026-04-20")
    assert old("move", "T2", "cancelled", "--on", "2026-04-21") == (0, ["T2 cancelled, charge 0.00"])


def test_repeat_in_warranty_keeps_allowance_rules(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("open", "S1", "--on", "2026-04-01")
    cycle(shop, "T1", "2026-04-01", ["LID", "LID"])
    assert shop("open", "S1", "--on", "2026-04-10") == (0, ["T2 opened, in warranty, repeat"])
    assert cycle(shop, "T2", "2026-04-11", ["FUSE", "MOTOR"]) == (0, ["T2 closed, charge 60.00"])


def test_repeat_decided_at_opening(old):
    old("open", "S1", "--on", "2026-05-03")
    cycle(old, "T2", "2026-05-03")
    assert old("open", "S1", "--on", "2026-05-04") == (0, ["T3 opened, out of warranty, repeat"])
    assert old("tickets") == (0, ["T1 | S1 | closed | 2026-04-01", "T2 | S1 | closed | 2026-05-03",
                                  "T3 | S1 | open | 2026-05-04"])
