"""Seed behaviour: collections. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S08")
def test_standing_late(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'tenant-card ann --on 2026-02-10', 0, ['ann | Ann Archer', 'email | ann@example.com', 'phone | 555-0101', 'lease 1 | A101 | since 2026-01-05', 'balance | 194.19', 'standing | overlocked', 'notes | 0', 'letters | 0'])


@pytest.mark.feature("S08")
def test_standing_overlocked(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'tenant-card ann --on 2026-03-05', 0, ['ann | Ann Archer', 'email | ann@example.com', 'phone | 555-0101', 'lease 1 | A101 | since 2026-01-05', 'balance | 194.19', 'standing | overlocked', 'notes | 0', 'letters | 0'])


@pytest.mark.feature("S08")
def test_standing_lien(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'tenant-card ann --on 2026-04-05', 0, ['ann | Ann Archer', 'email | ann@example.com', 'phone | 555-0101', 'lease 1 | A101 | since 2026-01-05', 'balance | 194.19', 'standing | lien', 'notes | 0', 'letters | 0'])


@pytest.mark.feature("S08")
def test_standing_current(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'delinquency --on 2026-04-05', 0, ['ann | 194.19 | 90 days | lien'])


@pytest.mark.feature("S08")
def test_delinquency(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'delinquency --on 2026-03-10', 0, ['bea-hale | 982.50 | 129 days | lien', 'gus-grant | 361.00 | 68 days | lien', 'hana-hale | 544.50 | 68 days | lien', 'iris-oakes | 240.00 | 68 days | lien', 'jory-pryce | 693.00 | 68 days | lien', 'sid-dunn | 234.00 | 68 days | lien', 'eli-ellis | 480.00 | 37 days | overlocked', 'oona-abbot | 363.00 | 37 days | overlocked', 'jun-judd | 95.00 | 9 days | late', 'otto-oakes | 104.00 | 9 days | late', 'tali-ellis | 94.00 | 9 days | late', 'will-hale | 152.50 | 9 days | late'])


@pytest.mark.feature("S08")
def test_aging(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'aging --on 2026-03-10', 0, ['tenant | current | 1-30 | 31-60 | 61-90 | 90+', 'bea-hale | 0.00 | 196.50 | 196.50 | 196.50 | 393.00', 'eli-ellis | 0.00 | 240.00 | 240.00 | 0.00 | 0.00', 'gus-grant | 0.00 | 123.00 | 119.00 | 119.00 | 0.00', 'hana-hale | 0.00 | 181.50 | 181.50 | 181.50 | 0.00', 'iris-oakes | 0.00 | 85.00 | 85.00 | 70.00 | 0.00', 'jory-pryce | 0.00 | 231.00 | 231.00 | 231.00 | 0.00', 'jun-judd | 0.00 | 95.00 | 0.00 | 0.00 | 0.00', 'oona-abbot | 0.00 | 181.50 | 181.50 | 0.00 | 0.00', 'otto-oakes | 0.00 | 104.00 | 0.00 | 0.00 | 0.00', 'sid-dunn | 0.00 | 104.00 | 104.00 | 26.00 | 0.00', 'tali-ellis | 0.00 | 94.00 | 0.00 | 0.00 | 0.00', 'will-hale | 0.00 | 152.50 | 0.00 | 0.00 | 0.00', 'total | 0.00 | 1788.00 | 1338.50 | 824.00 | 393.00'])


@pytest.mark.feature("S08")
def test_letters(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'send-letters --on 2026-02-10', 0, ['ann | late notice | invoice 1', 'ann | overlock notice | invoice 1'])


@pytest.mark.feature("S08")
def test_letters_once(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04', 'send-letters --on 2026-02-10'], 'send-letters --on 2026-02-11', 0, ['ann | late notice | invoice 2'])


@pytest.mark.feature("S08")
def test_write_off_too_soon(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'write-off 2 --reason gone --on 2026-03-01', 4, 'error: invoice 2 is only 28 days past due')


@pytest.mark.feature("S08")
def test_write_off_after_move_out(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04', 'move-out 1 --on 2026-02-15'], 'write-off 2 --reason gone --on 2026-02-16', 0, ['invoice 2: 45.00 written off'])


@pytest.mark.feature("S08")
def test_write_off_balance(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04', 'move-out 1 --on 2026-02-15', 'write-off 2 --reason gone --on 2026-02-16'], 'balance ann', 0, ['ann owes 149.19'])


@pytest.mark.feature("S08")
def test_write_offs_list(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'write-offs', 0, ['2025-07-15 | invoice 79 | bea-hale | 196.50 | uncollectable', '2025-08-15 | invoice 114 | bea-hale | 98.25 | uncollectable', '2025-11-15 | invoice 322 | eli-ellis | 143.00 | uncollectable', '2025-11-15 | invoice 364 | eli-ellis | 161.50 | uncollectable', '2025-12-15 | invoice 304 | jory-pryce | 231.00 | uncollectable', 'total | 830.25'])


@pytest.mark.feature("S08")
def test_payment_plan(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'payment-plan ann --installments 3 --on 2026-02-03', 0, ['plan 1: 194.19 in 3 installments', '2026-02-03 | 64.73', '2026-03-03 | 64.73', '2026-04-03 | 64.73'])


@pytest.mark.feature("S08")
def test_payment_plan_nothing_owed(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'payment-plan bob --installments 3 --on 2026-02-03', 4, 'error: bob owes nothing')


@pytest.mark.feature("S08")
def test_payment_plan_bad_count(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'payment-plan ann --installments 7 --on 2026-02-03', 2, 'error: installments must be 2 to 6')


@pytest.mark.feature("S08")
def test_payment_plans(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'payment-plans --on 2026-03-10', 0, ['1 | bea-hale | 769.50 | 3 | paid 0.00 | broken'])


@pytest.mark.feature("S08")
def test_auctions(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'auctions', 0, ['1 | lease 5 | 2025-10-20 | held | 180.00'])


@pytest.mark.feature("S08")
def test_call_list(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'call-list --on 2026-03-10', 0, ['bea-hale | Bea Hale | 555-2036 | 129 | 982.50 | lien', 'gus-grant | Gus Grant | 555-1259 | 68 | 361.00 | lien', 'hana-hale | Hana Hale | 555-1296 | 68 | 544.50 | lien', 'iris-oakes | Iris Oakes | 555-2295 | 68 | 240.00 | lien', 'jory-pryce | Jory Pryce | 555-2332 | 68 | 693.00 | lien', 'sid-dunn | Sid Dunn | 555-2628 | 68 | 234.00 | lien', 'eli-ellis | Eli Ellis | 555-1185 | 37 | 480.00 | overlocked', 'oona-abbot | Oona Abbot | 555-2517 | 37 | 363.00 | overlocked', 'jun-judd | Jun Judd | 555-1370 | 9 | 95.00 | late', 'otto-oakes | Otto Oakes | 555-1555 | 9 | 104.00 | late', 'tali-ellis | Tali Ellis | 555-2665 | 9 | 94.00 | late', 'will-hale | Will Hale | 555-2776 | 9 | 152.50 | late'])


@pytest.mark.feature("S08")
def test_promise(case):
    # seed: tests/test_collections.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02', 'bill --month 2026-03', 'bill --month 2026-04'], 'promise ann 40 --by 2026-02-20 --on 2026-02-10', 0, ['promise 1: ann pays 40.00 by 2026-02-20'])


@pytest.mark.feature("S08")
def test_overlock_sweep(case):
    # seed: tests/test_collections.py
    case('fixture', [], 'overlock-sweep --on 2026-03-10', 0, ['no lock left for A112', 'no lock left for B214', 'no lock left for B216', 'no lock left for C304', 'no lock left for C307', 'no lock left for C308', 'no lock left for C310', 'no lock left for C311'])
