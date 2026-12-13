"""T07 invoice lines."""
import pytest


@pytest.mark.feature("T07")
def test_add_charge(desk):
    # rule: T07.R2
    desk.ok("move-in A101 ann --on 2026-01-05")
    assert desk.ok("add-charge 1 cleaning 25 --on 2026-01-06") == ["invoice 1: cleaning 25.00 added"]
    assert desk.ok("invoice 1") == ["invoice 1 | ann | A101 | 2026-01 | due 2026-01-05", "rent | 39.19",
                                    "admin fee | 20.00", "cleaning | 25.00", "total | 84.19", "paid | 0.00",
                                    "balance | 84.19"]


@pytest.mark.feature("T07")
def test_charges_append_in_order(desk):
    # rule: T07.R2
    desk.ok("move-in A101 ann --on 2026-01-01")
    desk.ok("add-charge 1 'cut lock' 15 --on 2026-01-06")
    desk.ok("add-charge 1 cleaning 25.50 --on 2026-01-07")
    assert desk.ok("invoice 1")[1:5] == ["rent | 45.00", "admin fee | 20.00", "cut lock | 15.00", "cleaning | 25.50"]


@pytest.mark.feature("T07")
def test_reserved_labels_and_bad_amounts(desk):
    # rule: T07.R2
    desk.ok("move-in A101 ann --on 2026-01-05")
    for label in ("rent", "promotion", "insurance", "'admin fee'", "'late fee'", "'pet discount'"):
        desk.fails(f"add-charge 1 {label} 10 --on 2026-01-06", 2)
    desk.fails("add-charge 1 cleaning 0 --on 2026-01-06", 2)
    desk.fails("add-charge 1 cleaning -5 --on 2026-01-06", 2)
    desk.fails("add-charge 9 cleaning 5 --on 2026-01-06", 3)


@pytest.mark.feature("T07")
def test_added_charge_is_paid_and_owed(desk):
    # rule: T07.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("add-charge 1 cleaning 25 --on 2026-01-06")
    assert desk.ok("balance ann") == ["ann owes 84.19"]
    assert desk.ok("pay ann 84.19 --on 2026-01-07") == ["payment 1: 84.19 applied, 0.00 credit"]
    assert desk.ok("invoice 1")[-1] == "balance | 0.00"


@pytest.mark.feature("T07")
def test_added_charge_booked_as_fees(desk):
    # rule: T07.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("add-charge 1 cleaning 25 --on 2026-01-06")
    lines = desk.ok("trial-balance --month 2026-01")
    assert "4200 fees | 0.00 | 45.00" in lines
    assert lines[-1].endswith("| balanced")


@pytest.mark.feature("T04", "T07")
def test_added_charge_not_in_late_fee_base(desk):
    # rule: T07.R4
    # rule: T04.R2
    desk.ok("move-in C301 cy --on 2026-01-01")
    desk.ok("pay cy 230 --on 2026-01-01")
    desk.ok("bill --month 2026-02")
    desk.ok("add-charge 2 cleaning 100 --on 2026-02-02")
    assert desk.ok("assess-fees --on 2026-02-09") == ["assessed 1 late fee (31.50)"]
    assert desk.ok("invoice 2")[2:5] == ["cleaning | 100.00", "late fee | 31.50", "total | 341.50"]


@pytest.mark.feature("T07")
def test_waive_and_write_off_with_lines(desk):
    # rule: T07.R1
    # seed: lockbay/services/waivers.py
    desk.ok("move-in C301 cy --on 2026-01-01")
    desk.ok("pay cy 230 --on 2026-01-01")
    desk.ok("bill --month 2026-02")
    desk.ok("assess-fees --on 2026-02-09")
    desk.ok("waive-fee 2 --reason 'first time' --on 2026-02-10")
    assert desk.ok("invoice 2")[1:3] == ["rent | 210.00", "total | 210.00"]
    desk.ok("write-off 2 --reason 'gone' --on 2026-05-05")
    assert desk.ok("balance cy") == ["cy owes nothing"]


@pytest.mark.feature("T07")
def test_fixture_invoices_carried_over(fixture):
    # rule: T07.R1
    assert fixture.ok("invoices bea-hale")[-1] == "592 | 2026-03 | C307 | due 2026-03-01 | 196.50 | balance 196.50"
    assert fixture.ok("balance bea-hale") == ["bea-hale owes 982.50"]
    assert fixture.ok("doctor") == ["ok"]


@pytest.mark.feature("T07")
def test_fixture_invoice_takes_a_charge(fixture):
    # rule: T07.R1
    # rule: T07.R2
    assert fixture.ok("add-charge 592 'cut lock' 15 --on 2026-03-10") == ["invoice 592: cut lock 15.00 added"]
    shown = fixture.ok("invoice 592")
    assert shown[-4:] == ["cut lock | 15.00", "total | 211.50", "paid | 0.00", "balance | 211.50"]
    assert fixture.ok("balance bea-hale") == ["bea-hale owes 997.50"]
