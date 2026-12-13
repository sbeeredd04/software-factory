"""Seed behaviour: late_fees. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S06", "T04")
def test_fee_not_before_grace(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'assess-fees --on 2026-02-08', 0, ['assessed 2 late fees (30.00)'])


@pytest.mark.feature("S06", "T04")
def test_fee_after_grace(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'assess-fees --on 2026-02-09', 0, ['assessed 4 late fees (65.85)'])


@pytest.mark.feature("S06", "T04")
def test_fee_minimum(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R2
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'assess-fees --on 2026-02-09'], 'invoice 3', 0, ['invoice 3 | ann | A101 | 2026-02 | due 2026-02-01', 'rent | 45.00', 'late fee | 15.00', 'total | 60.00', 'paid | 0.00', 'balance | 60.00'])


@pytest.mark.feature("S06", "T04")
def test_fee_percent(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R2
    case('desk', ['move-in C301 cy --on 2026-01-01', 'pay cy 230 --on 2026-01-01', 'bill --month 2026-02', 'assess-fees --on 2026-02-09'], 'invoice 2', 0, ['invoice 2 | cy | C301 | 2026-02 | due 2026-02-01', 'rent | 210.00', 'late fee | 31.50', 'total | 241.50', 'paid | 0.00', 'balance | 241.50'])


@pytest.mark.feature("S06", "T04")
def test_fee_once(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'assess-fees --on 2026-02-09'], 'assess-fees --on 2026-02-20', 0, ['assessed 0 late fees (0.00)'])


@pytest.mark.feature("S06", "T04")
def test_fee_not_when_paid(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', 'pay bob 77.29 --on 2026-01-21', 'bill --month 2026-02', 'pay ann 45 --on 2026-02-02'], 'assess-fees --on 2026-02-09', 0, ['assessed 1 late fee (20.85)'])


@pytest.mark.feature("S06", "T04")
def test_fee_on_promo_net(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R2
    case('desk', ['add-promo HALF 50 --on 2026-01-01', 'move-in C301 cy --promo HALF --on 2026-01-01', 'assess-fees --on 2026-01-09'], 'invoice 1', 0, ['invoice 1 | cy | C301 | 2026-01 | due 2026-01-01', 'rent | 210.00', 'promotion | -105.00', 'admin fee | 20.00', 'late fee | 15.75', 'total | 140.75', 'paid | 0.00', 'balance | 140.75'])


@pytest.mark.feature("S06")
def test_fee_bad_day(case):
    # seed: tests/test_late_fees.py
    case('desk', [], 'assess-fees --on 2026-02-31', 2, "error: bad day: '2026-02-31'")


@pytest.mark.feature("S06", "T04")
def test_waive_fee(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'assess-fees --on 2026-02-09'], "waive-fee 3 --reason 'first time' --on 2026-02-10", 0, ['late fee 15.00 waived on invoice 3'])


@pytest.mark.feature("S06", "T04")
def test_waived_not_charged_again(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'assess-fees --on 2026-02-09', "waive-fee 3 --reason 'first time' --on 2026-02-10"], 'assess-fees --on 2026-02-11', 0, ['assessed 0 late fees (0.00)'])


@pytest.mark.feature("S06")
def test_waive_no_fee(case):
    # seed: tests/test_late_fees.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], "waive-fee 3 --reason 'x' --on 2026-02-08", 4, 'error: invoice 3 has no late fee')


@pytest.mark.feature("S06", "T04")
def test_waivers(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'assess-fees --on 2026-02-09', "waive-fee 3 --reason 'first time' --on 2026-02-10"], 'waivers --month 2026-02', 0, ['2026-02-10 | invoice 3 | 15.00 | first time', 'total | 15.00'])


@pytest.mark.feature("S06")
def test_fixture_assess(case):
    # seed: tests/test_late_fees.py
    case('fixture', [], 'assess-fees --on 2026-03-10', 0, ['assessed 0 late fees (0.00)'])


@pytest.mark.feature("S06")
def test_late_fee_report(case):
    # seed: tests/test_late_fees.py
    case('fixture', [], 'late-fee-report --month 2026-02', 0, ['charged | 12 | 161.50', 'waived | 0 | 0.00', 'paid | 40.00'])


@pytest.mark.feature("S06", "T04")
def test_plan_shields(case):
    # seed: tests/test_late_fees.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'payment-plan ann --installments 2 --on 2026-02-03'], 'assess-fees --on 2026-02-08', 0, ['assessed 1 late fee (15.00)'])
