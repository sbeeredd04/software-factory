"""Seed behaviour: payments. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S05")
def test_pay_exact(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann 59.19 --on 2026-01-06', 0, ['payment 1: 59.19 applied, 0.00 credit'])


@pytest.mark.feature("S05", "T12")
def test_pay_more_keeps_credit(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann 100 --on 2026-01-06', 4, 'error: ann owes 59.19')


@pytest.mark.feature("S05", "T12")
def test_credit_used_by_next_invoice(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06', 'bill --month 2026-02'], 'invoice 3', 0, ['invoice 3 | ann | A101 | 2026-02 | due 2026-02-01', 'rent | 45.00', 'total | 45.00', 'paid | 25.00', 'balance | 20.00'])


@pytest.mark.feature("S05")
def test_pay_oldest_first(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'pay bob 50 --on 2026-02-03'], 'invoices bob', 0, ['2 | 2026-01 | B201 | due 2026-01-20 | 77.29 | balance 27.29', '4 | 2026-02 | B201 | due 2026-02-01 | 148.00 | balance 148.00'])


@pytest.mark.feature("S05")
def test_pay_bad_amount(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann 12.345 --on 2026-01-06', 2, "error: bad amount: '12.345'")


@pytest.mark.feature("S05")
def test_pay_negative(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann -5 --on 2026-01-06', 2, "error: bad amount: '-5'")


@pytest.mark.feature("S05")
def test_pay_zero(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann 0 --on 2026-01-06', 2, 'error: amount must be more than 0')


@pytest.mark.feature("S05")
def test_pay_bad_method(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay ann 10 --method bitcoin --on 2026-01-06', 2, "error: bad payment method: 'bitcoin'")


@pytest.mark.feature("S05")
def test_pay_card(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 10 --method CARD --on 2026-01-06'], 'payments ann', 0, ['1 | 2026-01-06 | 10.00 | card'])


@pytest.mark.feature("S05")
def test_pay_unknown_tenant(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'pay zed 10 --on 2026-01-06', 3, 'error: no tenant zed')


@pytest.mark.feature("S05")
def test_payments_none(case):
    # seed: tests/test_payments.py
    case('desk', [], 'payments ann', 0, ['no payments'])


@pytest.mark.feature("S05")
def test_balance_owes(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'balance ann', 0, ['ann owes 59.19'])


@pytest.mark.feature("S05", "T12")
def test_balance_credit(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06'], 'balance ann', 0, ['ann has credit 25.00'])


@pytest.mark.feature("S05")
def test_balance_nothing(case):
    # seed: tests/test_payments.py
    case('desk', [], 'balance ann', 0, ['ann owes nothing'])


@pytest.mark.feature("S05")
def test_statement(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 50 --on 2026-01-06', 'bill --month 2026-02', 'pay ann 20 --on 2026-02-03'], 'statement ann', 0, ['2026-01-05 | invoice 1 | 59.19 | 59.19', '2026-01-06 | payment 1 | -50.00 | 9.19', '2026-02-01 | invoice 3 | 45.00 | 54.19', '2026-02-03 | payment 2 | -20.00 | 34.19'])


@pytest.mark.feature("S05")
def test_statement_empty(case):
    # seed: tests/test_payments.py
    case('desk', [], 'statement cy', 0, ['no activity'])


@pytest.mark.feature("S05", "T12")
def test_refund(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06'], 'refund ann 20 --on 2026-01-07', 0, ['refund 1: 20.00 to ann'])


@pytest.mark.feature("S05", "T12")
def test_refund_too_much(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06'], 'refund ann 70 --on 2026-01-07', 4, 'error: ann has only 25.00 credit')


@pytest.mark.feature("S05", "T12")
def test_refund_in_statement(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06', 'refund ann 20 --on 2026-01-07'], 'statement ann', 0, ['2026-01-05 | invoice 1 | 59.19 | 59.19', '2026-01-06 | payment 1 | -59.19 | 0.00', '2026-01-06 | payment 2 | -25.00 | -25.00', '2026-01-07 | refund 1 | 20.00 | -5.00'])


@pytest.mark.feature("S05")
def test_fixture_balance_bea(case):
    # seed: tests/test_payments.py
    case('fixture', [], 'balance bea-hale', 0, ['bea-hale owes 982.50'])


@pytest.mark.feature("S05")
def test_fixture_balance_ada(case):
    # seed: tests/test_payments.py
    case('fixture', [], 'balance ada-abbot', 0, ['ada-abbot owes nothing'])


@pytest.mark.feature("S05")
def test_fixture_payments_ada(case):
    # seed: tests/test_payments.py
    case('fixture', [], 'payments ada-abbot', 0, ['3 | 2025-01-06 | 162.99 | check', '22 | 2025-02-03 | 189.00 | cash', '59 | 2025-03-03 | 189.00 | card', '93 | 2025-04-03 | 189.00 | card', '139 | 2025-05-03 | 189.00 | card', '178 | 2025-06-02 | 189.00 | card', '231 | 2025-07-02 | 189.00 | cash', '284 | 2025-08-02 | 189.00 | cash', '331 | 2025-09-02 | 189.00 | cash', '380 | 2025-10-02 | 189.00 | check', '437 | 2025-11-04 | 189.00 | check', '490 | 2025-12-04 | 189.00 | card', '514 | 2026-01-02 | 189.00 | card', '571 | 2026-02-03 | 189.00 | card', '622 | 2026-03-04 | 189.00 | card'])


@pytest.mark.feature("S05")
def test_fixture_pay_bea(case):
    # seed: tests/test_payments.py
    case('fixture', [], 'pay bea-hale 200 --on 2026-03-11', 0, ['payment 637: 200.00 applied, 0.00 credit'])


@pytest.mark.feature("S05", "T12")
def test_credit_balances(case):
    # seed: tests/test_payments.py
    # rule: T12.R1
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 59.19 --on 2026-01-06', "lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-06", 'convert-lead 1 dana --on 2026-01-06'], 'credit-balances', 0, ['ann | 25.00', 'total | 25.00'])


@pytest.mark.feature("S05")
def test_deposit(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 10 --on 2026-01-06', 'pay bob 5 --method check --on 2026-01-06', 'pay bob 7 --method card --on 2026-01-06'], 'deposit --on 2026-01-06', 0, ['deposit 1: cash 10.00, checks 5.00, total 15.00'])


@pytest.mark.feature("S05")
def test_export_payments(case):
    # seed: tests/test_payments.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 10 --on 2026-01-06'], 'export-payments --month 2026-01', 0, ['id,received_on,tenant_id,method,amount,applied,credit', '1,2026-01-06,ann,cash,10.00,10.00,0.00'])


@pytest.mark.feature("S05")
def test_payments_report(case):
    # seed: tests/test_payments.py
    case('fixture', [], 'payments-report --month 2026-02', 0, ['cash | 7 | 983.75', 'card | 26 | 2961.19', 'check | 11 | 1774.26', 'total | 44 | 5719.20'])
