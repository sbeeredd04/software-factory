"""T12 no overpayments at the desk."""
import pytest


@pytest.mark.feature("S05", "T12")
def test_overpayment_refused(desk):
    # rule: T12.R1
    # seed: lockbay/services/payments.py
    desk.ok("move-in A101 ann --on 2026-01-05")
    assert desk.fails("pay ann 60 --on 2026-01-05", 4) == "error: ann owes 59.19"
    assert desk.ok("payments ann") == ["no payments"]


@pytest.mark.feature("S05", "T12")
def test_paying_with_nothing_owed_refused(desk):
    # rule: T12.R1
    # seed: lockbay/services/payments.py
    assert desk.fails("pay bob 10 --on 2026-01-05", 4) == "error: bob owes 0.00"


@pytest.mark.feature("S05", "T12")
def test_exact_and_partial_payments_still_taken(desk):
    # rule: T12.R1
    # seed: lockbay/services/payments.py
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("pay ann 30 --on 2026-01-05") == ["payment 1: 30.00 applied, 0.00 credit"]
    assert desk.ok("pay ann 74.19 --on 2026-01-06") == ["payment 2: 74.19 applied, 0.00 credit"]
    assert desk.ok("balance ann") == ["ann owes nothing"]


@pytest.mark.feature("T12")
def test_owed_counts_invoices_not_yet_due(desk):
    # rule: T12.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.fails("pay ann 104.20 --on 2026-01-05", 4) == "error: ann owes 104.19"


@pytest.mark.feature("S09", "T12")
def test_referral_reward_still_gives_credit(desk):
    # rule: T12.R2
    # seed: lockbay/services/referrals.py
    desk.ok("lead 'Dana Doe' dana@example.com referral --referrer bob --on 2026-01-02")
    assert desk.ok("convert-lead 1 dana --on 2026-01-05")[-1] == "referral credit 25.00 to bob"
    assert desk.ok("balance bob") == ["bob has credit 25.00"]
    assert desk.ok("move-in A101 bob --on 2026-01-06")[1] == "invoice 1: 57.74 due 2026-01-06"
    assert desk.ok("balance bob") == ["bob owes 32.74"]


@pytest.mark.feature("T01", "T12")
def test_autopay_run_not_limited_by_pay_rule(desk):
    # rule: T12.R2
    # rule: T01.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    assert desk.ok("autopay-run --on 2026-01-05") == ["ann | 59.19", "autopay: 1 charges (59.19)"]
