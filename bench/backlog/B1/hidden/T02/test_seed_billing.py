"""Seed behaviour: billing. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S04")
def test_bill_month(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'bill --month 2026-02', 0, ['billed 2 invoices for 2026-02 (193.00)'])


@pytest.mark.feature("S04")
def test_bill_twice(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'bill --month 2026-02', 0, ['billed 0 invoices for 2026-02 (0.00)'])


@pytest.mark.feature("S04")
def test_bill_skips_move_in_month(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20'], 'bill --month 2026-01', 0, ['billed 0 invoices for 2026-01 (0.00)'])


@pytest.mark.feature("S04")
def test_bill_bad_month(case):
    # seed: tests/test_billing.py
    case('desk', [], 'bill --month 2026-13', 2, "error: bad month: '2026-13'")


@pytest.mark.feature("S04")
def test_bill_none(case):
    # seed: tests/test_billing.py
    case('desk', [], 'bill --month 2026-02', 0, ['billed 0 invoices for 2026-02 (0.00)'])


@pytest.mark.feature("S04")
def test_bill_skips_ended(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'move-out 1 --on 2026-01-31'], 'bill --month 2026-02', 0, ['billed 1 invoice for 2026-02 (148.00)'])


@pytest.mark.feature("S04")
def test_bill_includes_ending_on_first(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'move-out 1 --on 2026-02-01'], 'bill --month 2026-02', 0, ['billed 2 invoices for 2026-02 (193.00)'])


@pytest.mark.feature("S04")
def test_monthly_invoice(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'invoice 4', 0, ['invoice 4 | bob | B201 | 2026-02 | due 2026-02-01', 'rent | 139.00', 'insurance | 9.00', 'total | 148.00', 'paid | 0.00', 'balance | 148.00'])


@pytest.mark.feature("S04")
def test_invoices_list(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02', 'bill --month 2026-03'], 'invoices bob', 0, ['2 | 2026-01 | B201 | due 2026-01-20 | 77.29 | balance 77.29', '4 | 2026-02 | B201 | due 2026-02-01 | 148.00 | balance 148.00', '6 | 2026-03 | B201 | due 2026-03-01 | 148.00 | balance 148.00'])


@pytest.mark.feature("S04")
def test_invoices_none(case):
    # seed: tests/test_billing.py
    case('desk', [], 'invoices ann', 0, ['no invoices'])


@pytest.mark.feature("S04")
def test_invoice_missing(case):
    # seed: tests/test_billing.py
    case('desk', [], 'invoice 77', 3, 'error: no invoice 77')


@pytest.mark.feature("S04")
def test_invoice_paid_part(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 20 --on 2026-01-06'], 'invoice 1', 0, ['invoice 1 | ann | A101 | 2026-01 | due 2026-01-05', 'rent | 39.19', 'admin fee | 20.00', 'total | 59.19', 'paid | 20.00', 'balance | 39.19'])


@pytest.mark.feature("S04")
def test_fixture_invoice_1(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'invoice 1', 0, ['invoice 1 | ada-abbot | C303 | 2025-01 | due 2025-01-02', 'rent | 159.68', 'promotion | -39.92', 'insurance | 23.23', 'admin fee | 20.00', 'total | 162.99', 'paid | 162.99', 'balance | 0.00'])


@pytest.mark.feature("S04")
def test_fixture_invoices_ada(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'invoices ada-abbot', 0, ['1 | 2025-01 | C303 | due 2025-01-02 | 162.99 | balance 0.00', '21 | 2025-02 | C303 | due 2025-02-01 | 189.00 | balance 0.00', '52 | 2025-03 | C303 | due 2025-03-01 | 189.00 | balance 0.00', '87 | 2025-04 | C303 | due 2025-04-01 | 189.00 | balance 0.00', '132 | 2025-05 | C303 | due 2025-05-01 | 189.00 | balance 0.00', '180 | 2025-06 | C303 | due 2025-06-01 | 189.00 | balance 0.00', '227 | 2025-07 | C303 | due 2025-07-01 | 189.00 | balance 0.00', '275 | 2025-08 | C303 | due 2025-08-01 | 189.00 | balance 0.00', '318 | 2025-09 | C303 | due 2025-09-01 | 189.00 | balance 0.00', '360 | 2025-10 | C303 | due 2025-10-01 | 189.00 | balance 0.00', '403 | 2025-11 | C303 | due 2025-11-01 | 189.00 | balance 0.00', '447 | 2025-12 | C303 | due 2025-12-01 | 189.00 | balance 0.00', '491 | 2026-01 | C303 | due 2026-01-01 | 189.00 | balance 0.00', '535 | 2026-02 | C303 | due 2026-02-01 | 189.00 | balance 0.00', '578 | 2026-03 | C303 | due 2026-03-01 | 189.00 | balance 0.00'])


@pytest.mark.feature("S04")
def test_fixture_bill_april(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'bill --month 2026-04', 0, ['billed 35 invoices for 2026-04 (4908.00)'])


@pytest.mark.feature("S04")
def test_fixture_bill_march_again(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'bill --month 2026-03', 0, ['billed 0 invoices for 2026-03 (0.00)'])


@pytest.mark.feature("S04")
def test_export_invoices(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'export-invoices 2026-02 {tmp}/inv.csv', 0, ['exported 2 invoices'])


@pytest.mark.feature("S04")
def test_rent_roll(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'rent-roll --on 2026-03-10', 0, ['A101 | vera-grant | 45.00 | since 2025-05-31', 'A102 | nora-nash | 45.00 | since 2025-11-08', 'A107 | zane-ford | 45.00 | since 2025-02-14', 'A108 | kai-keane | 45.00 | since 2025-10-05', 'A110 | tali-ellis | 75.00 | since 2025-05-17', 'A112 | iris-oakes | 75.00 | since 2025-03-29', 'A114 | pete-brook | 89.00 | since 2026-01-18', 'A115 | uma-abbot | 75.00 | since 2025-02-03', 'A116 | mae-shaw | 89.00 | since 2025-09-21', 'A117 | lena-lowe | 75.00 | since 2025-01-19', 'B201 | ugo-ford | 125.00 | since 2025-05-18', 'B202 | dora-judd | 139.00 | since 2025-10-02', 'B206 | saul-shaw | 125.00 | since 2025-01-31', 'B207 | hugo-nash | 125.00 | since 2025-03-28', 'B208 | lou-reyes | 125.00 | since 2025-04-11', 'B210 | rosa-reyes | 125.00 | since 2025-01-30', 'B211 | will-hale | 125.00 | since 2025-06-03', 'B212 | yara-ellis | 139.00 | since 2025-12-19', 'B213 | jun-judd | 85.00 | since 2025-01-16', 'B214 | sid-dunn | 85.00 | since 2025-04-29', 'B215 | otto-oakes | 85.00 | since 2025-01-26', 'B216 | gus-grant | 89.00 | since 2025-01-11', 'B217 | gia-marsh | 89.00 | since 2025-11-22', 'C301 | milo-marsh | 165.00 | since 2025-01-22', 'C303 | ada-abbot | 165.00 | since 2025-01-02', 'C304 | oona-abbot | 165.00 | since 2025-04-18', 'C307 | bea-hale | 165.00 | since 2025-02-22', 'C308 | hana-hale | 165.00 | since 2025-01-12', 'C309 | cora-cole | 210.00 | since 2025-01-05', 'C310 | eli-ellis | 210.00 | since 2026-01-02', 'C311 | jory-pryce | 210.00 | since 2025-04-08', 'C312 | cyd-irwin | 210.00 | since 2025-02-23', 'C314 | vic-brook | 210.00 | since 2025-02-04', 'C315 | quin-quill | 295.00 | since 2025-01-29', 'C316 | kit-quill | 295.00 | since 2025-12-16', 'C317 | abel-grant | 295.00 | since 2025-10-04', 'total | 4879.00'])


@pytest.mark.feature("S04")
def test_revenue(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'revenue --month 2026-02', 0, ['rent | 5630.00', 'insurance | 387.00', 'late fee | 161.50', 'billed | 6178.50', 'collected | 5719.20'])


@pytest.mark.feature("S04")
def test_receipt(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'pay ann 30 --on 2026-01-06'], 'receipt 1', 0, ['Lockbay Self Storage', 'receipt for payment 1', '2026-01-06 | ann | cash | 30.00', 'invoice 1 (2026-01) | 30.00', 'credit | 0.00'])


@pytest.mark.feature("S04")
def test_send_statements(case):
    # seed: tests/test_billing.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in B201 bob --insurance p2000 --on 2026-01-20', 'bill --month 2026-02'], 'send-statements --month 2026-02 --on 2026-02-05', 0, ['ann@example.com | Statement for 2026-02: balance 104.19', 'bob@example.com | Statement for 2026-02: balance 225.29'])


@pytest.mark.feature("S04")
def test_forecast(case):
    # seed: tests/test_billing.py
    case('fixture', [], 'forecast --month 2026-04', 0, ['S | 198.00', 'M | 1019.00', 'L | 2009.00', 'XL | 1682.00', 'total | 4908.00 | 35 leases'])
