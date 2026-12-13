"""T04 new late fee policy."""
import pytest


@pytest.mark.feature("S06", "T04")
def test_no_late_fee_until_more_than_seven_days(desk):
    # rule: T04.R1
    # seed: lockbay/services/late_fees.py
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("assess-fees --on 2026-02-08") == ["assessed 0 late fees (0.00)"]
    assert desk.ok("assess-fees --on 2026-02-09") == ["assessed 1 late fee (15.00)"]


@pytest.mark.feature("S06", "T04")
def test_late_fee_is_fifteen_percent(desk):
    # rule: T04.R2
    # seed: lockbay/services/late_fees.py
    desk.ok("move-in C301 cy --on 2026-01-01")
    desk.ok("pay cy 230 --on 2026-01-01")
    desk.ok("bill --month 2026-02")
    assert desk.ok("assess-fees --on 2026-02-09") == ["assessed 1 late fee (31.50)"]
    assert desk.ok("invoice 2")[2] == "late fee | 31.50"


@pytest.mark.feature("S06", "T04")
def test_late_fee_after_promotion(desk):
    # rule: T04.R2
    # seed: lockbay/services/proration.py
    desk.ok("add-promo TEN 10 --on 2026-01-01")
    desk.ok("move-in C301 cy --on 2026-01-05 --promo TEN")
    assert desk.ok("assess-fees --on 2026-01-12") == ["assessed 0 late fees (0.00)"]
    assert desk.ok("assess-fees --on 2026-01-13") == ["assessed 1 late fee (24.69)"]


@pytest.mark.feature("T01", "T04")
def test_late_fee_after_autopay_discount(desk):
    # rule: T04.R2
    # rule: T01.R4
    desk.ok("move-in B201 bob --on 2026-01-01")
    desk.ok("pay bob 159 --on 2026-01-01")
    desk.ok("autopay bob --card 4242 --on 2026-01-02")
    desk.ok("bill --month 2026-02")
    assert desk.ok("assess-fees --on 2026-02-09") == ["assessed 1 late fee (19.81)"]


@pytest.mark.feature("S06", "T04")
def test_late_fee_still_charged_once(desk):
    # rule: T04.R2
    # seed: lockbay/services/late_fees.py
    desk.ok("move-in A101 ann --on 2026-01-01")
    desk.ok("assess-fees --on 2026-01-09")
    assert desk.ok("assess-fees --on 2026-01-20") == ["assessed 0 late fees (0.00)"]


@pytest.mark.feature("S06", "T04")
def test_agreement_states_the_new_policy(desk):
    # rule: T04.R1
    # seed: lockbay/services/agreement.py
    desk.ok("move-in A101 ann --on 2026-01-05")
    terms = [line for line in desk.ok("agreement 1") if "late fee" in line]
    assert len(terms) == 1
    assert "15%" in terms[0] and "15.00" in terms[0] and "7 days" in terms[0]
