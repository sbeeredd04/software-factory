"""T05 military discount."""
import pytest


@pytest.mark.feature("T05")
def test_military_on_and_off(desk):
    # rule: T05.R1
    assert desk.ok("military ann --on 2026-01-02") == ["military discount on for ann"]
    desk.fails("military ann --on 2026-01-02", 4)
    assert desk.ok("military-off ann --on 2026-01-03") == ["military discount off for ann"]
    desk.fails("military-off ann --on 2026-01-03", 4)
    desk.fails("military zed --on 2026-01-03", 3)


@pytest.mark.feature("T05")
def test_military_discount_on_monthly_invoice(desk):
    # rule: T05.R2
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("military bob --on 2026-01-20")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:] == ["rent | 139.00", "military discount | -13.90", "insurance | 9.00",
                                        "total | 134.10", "paid | 0.00", "balance | 134.10"]


@pytest.mark.feature("T01", "T05")
def test_military_discount_on_move_in_rounds_down(desk):
    # rule: T05.R2
    # rule: T01.R5
    desk.ok("military ann --on 2026-01-02")
    assert desk.ok("move-in A101 ann --on 2026-01-05")[1] == "invoice 1: 55.28 due 2026-01-05"
    assert desk.ok("invoice 1")[1:4] == ["rent | 39.19", "military discount | -3.91", "admin fee | 20.00"]


@pytest.mark.feature("T01", "T05")
def test_military_discount_after_promotion_and_from_rent(desk):
    # rule: T05.R2
    # rule: T01.R5
    desk.ok("add-promo TEN 10 --on 2026-01-01")
    desk.ok("military ann --on 2026-01-02")
    desk.ok("move-in A101 ann --on 2026-01-05 --promo TEN")
    assert desk.ok("invoice 1")[1:6] == ["rent | 39.19", "promotion | -3.92", "military discount | -3.91",
                                         "admin fee | 20.00", "total | 51.36"]


@pytest.mark.feature("T01", "T05")
def test_two_discounts_ordered_by_label(desk):
    # rule: T05.R2
    # rule: T01.R5
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("military bob --on 2026-01-20")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:6] == ["rent | 139.00", "autopay discount | -6.95", "military discount | -13.90",
                                         "insurance | 9.00", "total | 127.15"]


@pytest.mark.feature("T05")
def test_no_military_discount_after_removal(desk):
    # rule: T05.R2
    desk.ok("military ann --on 2026-01-02")
    desk.ok("military-off ann --on 2026-01-03")
    assert desk.ok("move-in A101 ann --on 2026-01-05")[1] == "invoice 1: 59.19 due 2026-01-05"


@pytest.mark.feature("T05")
def test_tenant_shows_military(desk):
    # rule: T05.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("military ann --on 2026-01-06")
    assert desk.ok("tenant ann") == ["ann | Ann Archer | ann@example.com | 555-0101", "gate code 100001",
                                     "lease 1 | A101 | since 2026-01-05", "military discount"]
