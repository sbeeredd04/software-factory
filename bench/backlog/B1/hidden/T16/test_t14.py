"""T14 flat autopay discount."""
import pytest


@pytest.mark.feature("T01", "T14")
def test_flat_autopay_discount(desk):
    # rule: T14.R1
    # rule: T01.R4
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    assert desk.ok("bill --month 2026-02") == ["billed 1 invoice for 2026-02 (145.00)"]
    assert desk.ok("invoice 2") == ["invoice 2 | bob | B201 | 2026-02 | due 2026-02-01", "rent | 139.00",
                                    "autopay discount | -3.00", "insurance | 9.00", "total | 145.00",
                                    "paid | 0.00", "balance | 145.00"]


@pytest.mark.feature("T14")
def test_flat_discount_never_below_zero(desk):
    # rule: T14.R2
    desk.ok("add-unit D401 5x5 2 --on 2026-01-01")
    desk.ok("move-in D401 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:4] == ["rent | 2.00", "autopay discount | -2.00", "total | 0.00"]
    assert desk.ok("trial-balance --month 2026-02")[-1].endswith("| balanced")


@pytest.mark.feature("T14")
def test_flat_discount_small_unit(desk):
    # rule: T14.R1
    desk.ok("add-unit D401 5x5 45.99 --on 2026-01-01")
    desk.ok("move-in D401 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:4] == ["rent | 45.99", "autopay discount | -3.00", "total | 42.99"]


@pytest.mark.feature("T04", "T14")
def test_late_fee_after_flat_discount(desk):
    # rule: T14.R1
    # rule: T04.R2
    desk.ok("move-in B201 bob --on 2026-01-01")
    desk.ok("pay bob 159 --on 2026-01-01")
    desk.ok("autopay bob --card 4242 --on 2026-01-02")
    desk.ok("bill --month 2026-02")
    assert desk.ok("assess-fees --on 2026-02-09") == ["assessed 1 late fee (20.40)"]


@pytest.mark.feature("T05", "T14")
def test_flat_and_military_discounts(desk):
    # rule: T14.R1
    # rule: T05.R2
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("military bob --on 2026-01-20")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:6] == ["rent | 139.00", "autopay discount | -3.00", "military discount | -13.90",
                                         "insurance | 9.00", "total | 131.10"]
