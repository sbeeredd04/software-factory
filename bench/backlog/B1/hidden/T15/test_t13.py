"""T13 transfers."""
import pytest


@pytest.mark.feature("T13")
def test_transfer(desk):
    # rule: T13.R1
    # rule: T13.R2
    # rule: T13.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    assert desk.ok("transfer 1 A102 --on 2026-01-20") == ["lease 1 ended on 2026-01-19", "lease 2: A102 to ann from 2026-01-20",
                                                          "invoice 2: 34.45 due 2026-01-20"]
    assert desk.ok("invoice 2")[1:3] == ["rent | 34.45", "total | 34.45"]


@pytest.mark.feature("T13")
def test_transfer_keeps_protection_plan(desk):
    # rule: T13.R1
    # rule: T13.R2
    desk.ok("move-in A101 bob --on 2026-01-05 --insurance p2000")
    desk.ok("transfer 1 B201 --on 2026-01-20")
    assert desk.ok("invoice 2")[1:4] == ["rent | 53.81", "insurance | 3.48", "total | 57.29"]
    assert desk.ok("leases")[-1] == "2 | B201 | bob | 2026-01-20 | open | 139.00"


@pytest.mark.feature("T13")
def test_transfer_uses_street_rate_without_promotion(desk):
    # rule: T13.R1
    desk.ok("add-promo TEN 10 --on 2026-01-01")
    desk.ok("move-in A101 ann --on 2026-01-01 --promo TEN")
    desk.ok("set-rate A102 99 --on 2026-01-02")
    desk.ok("transfer 1 A102 --on 2026-02-01")
    assert desk.ok("invoice 2")[1:3] == ["rent | 99.00", "total | 99.00"]


@pytest.mark.feature("T13")
def test_transfer_frees_and_fills_units(desk):
    # rule: T13.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("transfer 1 A102 --on 2026-01-20")
    assert desk.ok("units")[:2] == ["A101 | S | 5x5 | standard | 45.00 | available",
                                    "A102 | M | 5x10 | standard | 89.00 | occupied"]
    assert desk.ok("doctor") == ["ok"]


@pytest.mark.feature("T13")
def test_transfer_refusals(desk):
    # rule: T13.R1
    # seed: lockbay/services/leases.py
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("move-in B201 bob --on 2026-01-05")
    desk.fails("transfer 1 B201 --on 2026-01-20", 4)
    desk.fails("transfer 1 A102 --on 2026-01-05", 4)
    desk.fails("transfer 9 A102 --on 2026-01-20", 3)
    desk.fails("transfer 1 Z999 --on 2026-01-20", 3)
    desk.ok("move-out 2 --on 2026-01-10")
    desk.fails("transfer 2 A102 --on 2026-01-20", 4)


@pytest.mark.feature("T02", "T13")
def test_transfer_into_unit_held_for_someone_else(desk):
    # rule: T02.R3
    # rule: T13.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("hold A102 bob --on 2026-01-20")
    assert desk.fails("transfer 1 A102 --on 2026-01-20", 4) == "error: unit A102 is held for bob"
    assert desk.ok("leases")[0] == "1 | A101 | ann | 2026-01-05 | open | 45.00"


@pytest.mark.feature("T02", "T13")
def test_holder_transfers_into_held_unit(desk):
    # rule: T02.R4
    # rule: T13.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("hold A102 ann --on 2026-01-20")
    desk.ok("transfer 1 A102 --on 2026-01-21")
    assert desk.ok("holds --on 2026-01-21") == ["no holds"]
