"""F7: the ticket list."""
import pytest

pytestmark = pytest.mark.feature("F7")


def test_no_tickets(shop):
    assert shop("tickets") == (0, ["no tickets"])


def test_ordered_by_day_then_number(shop):
    for n in range(1, 11):
        shop("sell", f"U{n}", "KX1", "ann", "--on", "2026-01-01")
    days = {1: "2026-02-03", 2: "2026-02-02", 3: "2026-02-01", 4: "2026-02-05", 5: "2026-02-05",
            6: "2026-02-05", 7: "2026-02-05", 8: "2026-02-05", 9: "2026-02-05", 10: "2026-02-02"}
    for n in range(1, 11):
        shop("open", f"U{n}", "--on", days[n])
    code, lines = shop("tickets")
    assert code == 0
    assert [line.split(" | ")[0] for line in lines] == \
        ["T3", "T2", "T10", "T1", "T4", "T5", "T6", "T7", "T8", "T9"]
    assert lines[2] == "T10 | U10 | open | 2026-02-02"


def test_filter_by_status(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-01-01")
    shop("sell", "S2", "KX1", "ann", "--on", "2026-01-01")
    shop("open", "S1", "--on", "2026-02-01")
    shop("open", "S2", "--on", "2026-02-01")
    shop("move", "T2", "diagnosed", "--on", "2026-02-02")
    assert shop("tickets", "--status", "diagnosed") == (0, ["T2 | S2 | diagnosed | 2026-02-01"])
    assert shop("tickets", "--status", "closed") == (0, ["no tickets"])


def test_unknown_status_filter_refused(shop):
    assert shop("tickets", "--status", "lost") == (2, [])
