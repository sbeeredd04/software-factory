"""F14: sales tax by region."""
import pytest

pytestmark = pytest.mark.feature("F14")


def out_of_warranty(shop, region):
    shop("sell", "S1", "TS3", "cus", "--on", "2023-01-01", "--region", region)
    shop("open", "S1", "--on", "2026-03-01")
    shop("move", "T1", "diagnosed", "--on", "2026-03-01")
    return shop


def close(shop, day="2026-03-02"):
    shop("move", "T1", "repaired", "--on", day)
    return shop("move", "T1", "closed", "--on", day)


@pytest.mark.parametrize("region, charge", [("US", "73.20"), ("EU", "87.84"), ("AU", "80.52")])
def test_repair_charge_includes_tax(shop, region, charge):
    out_of_warranty(shop, region)
    shop("use", "T1", "LID", "--qty", "2")
    shop("use", "T1", "FUSE")
    assert close(shop) == (0, [f"T1 closed, charge {charge}"])


def test_tax_rounds_half_up(shop):
    shop("add-part", "PANEL", "28.25")
    out_of_warranty(shop, "AU")
    shop("use", "T1", "PANEL")
    assert close(shop) == (0, ["T1 closed, charge 80.58"])


def test_tax_after_labour_share(shop):
    shop("add-part", "CLIP", "3.50")
    out_of_warranty(shop, "EU")
    shop("move", "T1", "cancelled", "--on", "2026-03-01")
    shop("sell", "S2", "KX1", "cus", "--on", "2023-01-01")
    shop("open", "S2", "--on", "2026-03-01")
    shop("move", "T2", "diagnosed", "--on", "2026-03-01")
    shop("use", "T2", "MOTOR", "--qty", "5")
    shop("use", "T2", "CLIP")
    shop("move", "T2", "repaired", "--on", "2026-03-02")
    assert shop("move", "T2", "closed", "--on", "2026-03-02") == (0, ["T2 closed, charge 418.84"])


def test_diagnosis_fee_includes_tax(shop):
    out_of_warranty(shop, "EU")
    assert shop("move", "T1", "cancelled", "--on", "2026-03-02") == (0, ["T1 cancelled, charge 24.00"])


def test_parts_beyond_allowance_taxed(shop):
    shop("sell", "S1", "KX1", "cus", "--on", "2026-03-15", "--region", "AU")
    shop("open", "S1", "--on", "2026-04-01")
    shop("move", "T1", "diagnosed", "--on", "2026-04-01")
    shop("use", "T1", "LID", "--qty", "5")
    assert close(shop, "2026-04-02") == (0, ["T1 closed, charge 27.50"])


def test_free_repair_stays_free(shop):
    shop("sell", "S1", "KX1", "cus", "--on", "2026-03-15", "--region", "EU")
    shop("open", "S1", "--on", "2026-04-01")
    shop("move", "T1", "diagnosed", "--on", "2026-04-01")
    shop("use", "T1", "LID")
    assert close(shop, "2026-04-02") == (0, ["T1 closed, charge 0.00"])


@pytest.mark.parametrize("region, paid", [("US", "48.00"), ("EU", "57.60"), ("AU", "52.80")])
def test_extension_price_includes_tax(shop, region, paid):
    shop("sell", "S1", "BL2", "cus", "--on", "2026-03-15", "--region", region)
    day = "2028-03-01" if region == "EU" else "2026-09-01"
    code, lines = shop("extend", "S1", "6", "--on", day)
    assert code == 0
    assert lines[0].endswith(f", paid {paid}")
