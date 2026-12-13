"""F15: regions overview."""
import pytest

pytestmark = pytest.mark.feature("F15")


def test_no_units(shop):
    assert shop("regions", "--on", "2026-04-01") == (0, ["no units"])


def test_overview(shop):
    shop("sell", "U1", "KX1", "ann", "--on", "2026-03-15")
    shop("sell", "U2", "TS3", "bob", "--on", "2026-01-01")
    shop("sell", "E1", "TS3", "eve", "--on", "2026-01-01", "--region", "EU")
    shop("sell", "A1", "BL2", "kim", "--on", "2026-03-15", "--region", "AU")
    shop("open", "U1", "--on", "2026-04-01")
    shop("open", "U2", "--on", "2026-04-01")
    shop("move", "T2", "cancelled", "--on", "2026-04-01")
    shop("open", "E1", "--on", "2026-04-01")
    shop("move", "T3", "diagnosed", "--on", "2026-04-02")
    shop("move", "T3", "repaired", "--on", "2026-04-02")
    assert shop("regions", "--on", "2026-04-03") == (0, [
        "AU | 1 units | 1 covered | 0 active tickets",
        "EU | 1 units | 1 covered | 1 active tickets",
        "US | 2 units | 1 covered | 1 active tickets",
    ])


def test_closed_not_active_and_coverage_by_day(shop):
    shop("sell", "A1", "BL2", "kim", "--on", "2026-03-15", "--region", "AU")
    shop("open", "A1", "--on", "2026-04-01")
    for status in ("diagnosed", "repaired", "closed"):
        shop("move", "T1", status, "--on", "2026-04-02")
    assert shop("regions", "--on", "2026-09-15") == (0, ["AU | 1 units | 0 covered | 0 active tickets"])
    assert shop("regions", "--on", "2026-03-14") == (0, ["AU | 1 units | 0 covered | 0 active tickets"])
