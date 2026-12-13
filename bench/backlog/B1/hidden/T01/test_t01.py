"""T01 autopay."""
import pytest


@pytest.mark.feature("T01")
def test_autopay_sign_up(desk):
    # rule: T01.R1
    assert desk.ok("autopay ann --card 4242 --on 2026-01-02") == ["autopay on for ann (card ending 4242)"]


@pytest.mark.feature("T01")
def test_autopay_card_must_be_four_digits(desk):
    # rule: T01.R1
    desk.fails("autopay ann --card 424 --on 2026-01-02", 2)
    desk.fails("autopay ann --card 42a4 --on 2026-01-02", 2)
    desk.fails("autopay ann --card 42424 --on 2026-01-02", 2)


@pytest.mark.feature("T01")
def test_autopay_sign_up_again_replaces_card(desk):
    # rule: T01.R1
    # rule: T01.R6
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    assert desk.ok("autopay ann --card 1111 --on 2026-01-03") == ["autopay on for ann (card ending 1111)"]
    assert desk.ok("tenant ann") == ["ann | Ann Archer | ann@example.com | 555-0101", "gate code 100001",
                                     "autopay card ending 1111"]


@pytest.mark.feature("T01")
def test_autopay_unknown_tenant(desk):
    # rule: T01.R1
    # seed: lockbay/services/tenants.py
    desk.fails("autopay zed --card 4242 --on 2026-01-02", 3)


@pytest.mark.feature("T01")
def test_autopay_off(desk):
    # rule: T01.R2
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    assert desk.ok("autopay-off ann --on 2026-01-03") == ["autopay off for ann"]
    assert desk.ok("tenant ann") == ["ann | Ann Archer | ann@example.com | 555-0101", "gate code 100001"]


@pytest.mark.feature("T01")
def test_autopay_off_refused_when_not_on_autopay(desk):
    # rule: T01.R2
    desk.fails("autopay-off bob --on 2026-01-03", 4)
    desk.ok("autopay bob --card 4242 --on 2026-01-02")
    desk.ok("autopay-off bob --on 2026-01-03")
    desk.fails("autopay-off bob --on 2026-01-04", 4)


@pytest.mark.feature("T01")
def test_autopay_run_charges_what_is_due(desk):
    # rule: T01.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    for tenant in ("ann", "bob", "cy"):
        desk.ok(f"autopay {tenant} --card 4242 --on 2026-01-21")
    assert desk.ok("autopay-run --on 2026-01-25") == ["ann | 59.19", "bob | 77.29", "autopay: 2 charges (136.48)"]
    assert desk.ok("payments ann")[-1].endswith("| 59.19 | card")
    assert desk.ok("balance ann") == ["ann owes nothing"]
    assert desk.ok("balance bob") == ["bob owes nothing"]


@pytest.mark.feature("T01")
def test_autopay_run_skips_invoices_not_yet_due(desk):
    # rule: T01.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("autopay-run --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("autopay-run --on 2026-01-31") == ["autopay: 0 charges (0.00)"]
    assert len(desk.ok("payments ann")) == 1


@pytest.mark.feature("T01")
def test_autopay_run_ignores_tenants_off_autopay(desk):
    # rule: T01.R3
    # rule: T01.R2
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("autopay-off ann --on 2026-01-06")
    assert desk.ok("autopay-run --on 2026-01-10") == ["autopay: 0 charges (0.00)"]
    assert desk.ok("balance ann") == ["ann owes 59.19"]


@pytest.mark.feature("T01")
def test_monthly_invoice_gets_autopay_discount(desk):
    # rule: T01.R4
    # rule: T01.R5
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    assert desk.ok("bill --month 2026-02") == ["billed 1 invoice for 2026-02 (141.05)"]
    assert desk.ok("invoice 2") == ["invoice 2 | bob | B201 | 2026-02 | due 2026-02-01", "rent | 139.00",
                                    "autopay discount | -6.95", "insurance | 9.00", "total | 141.05",
                                    "paid | 0.00", "balance | 141.05"]


@pytest.mark.feature("T01")
def test_autopay_discount_rounds_down(desk):
    # rule: T01.R5
    desk.ok("add-unit D401 5x5 45.99 --on 2026-01-01")
    desk.ok("move-in D401 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:4] == ["rent | 45.99", "autopay discount | -2.29", "total | 43.70"]


@pytest.mark.feature("T01")
def test_move_in_invoice_has_no_autopay_discount(desk):
    # rule: T01.R4
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    assert desk.ok("move-in A101 ann --on 2026-01-05")[1] == "invoice 1: 59.19 due 2026-01-05"


@pytest.mark.feature("T01")
def test_no_discount_once_off_autopay(desk):
    # rule: T01.R4
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    desk.ok("autopay-off bob --on 2026-01-25")
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:4] == ["rent | 139.00", "insurance | 9.00", "total | 148.00"]


@pytest.mark.feature("T01")
def test_discounts_keep_the_books_balanced(desk):
    # rule: T01.R4
    # seed: lockbay/services/journal.py
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    desk.ok("bill --month 2026-02")
    assert desk.ok("trial-balance --month 2026-02")[-1].endswith("| balanced")
