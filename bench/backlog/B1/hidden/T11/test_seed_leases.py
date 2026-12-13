"""Seed behaviour: leases. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S03")
def test_move_in_first_of_month(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in A101 ann --on 2026-02-01', 0, ['lease 1: A101 to ann from 2026-02-01', 'invoice 1: 65.00 due 2026-02-01'])


@pytest.mark.feature("S03")
def test_move_in_prorated(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in A102 ann --on 2026-01-17', 0, ['lease 1: A102 to ann from 2026-01-17', 'invoice 1: 63.06 due 2026-01-17'])


@pytest.mark.feature("S03")
def test_move_in_invoice_lines(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A102 ann --on 2026-01-17'], 'invoice 1', 0, ['invoice 1 | ann | A102 | 2026-01 | due 2026-01-17', 'rent | 43.06', 'admin fee | 20.00', 'total | 63.06', 'paid | 0.00', 'balance | 63.06'])


@pytest.mark.feature("S03")
def test_move_in_with_insurance(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in B201 bob --insurance p5000 --on 2026-01-10'], 'invoice 1', 0, ['invoice 1 | bob | B201 | 2026-01 | due 2026-01-10', 'rent | 98.65', 'insurance | 10.65', 'admin fee | 20.00', 'total | 129.30', 'paid | 0.00', 'balance | 129.30'])


@pytest.mark.feature("S03")
def test_move_in_promo(case):
    # seed: tests/test_leases.py
    case('desk', ['add-promo SAVE20 20 --on 2026-01-01', 'move-in C301 cy --promo save20 --on 2026-01-20'], 'invoice 1', 0, ['invoice 1 | cy | C301 | 2026-01 | due 2026-01-20', 'rent | 81.29', 'promotion | -16.26', 'admin fee | 20.00', 'total | 85.03', 'paid | 0.00', 'balance | 85.03'])


@pytest.mark.feature("S03")
def test_move_in_expired_promo(case):
    # seed: tests/test_leases.py
    case('desk', ['add-promo SAVE20 20 --until 2026-01-15 --on 2026-01-01'], 'move-in C301 cy --promo SAVE20 --on 2026-01-20', 4, 'error: promotion SAVE20 ended on 2026-01-15')


@pytest.mark.feature("S03")
def test_move_in_unknown_promo(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in C301 cy --promo NOPE --on 2026-01-20', 3, 'error: no promotion NOPE')


@pytest.mark.feature("S03")
def test_move_in_occupied(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'move-in A101 bob --on 2026-01-06', 4, 'error: unit A101 is not available')


@pytest.mark.feature("S03")
def test_move_in_unknown_unit(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in Z101 bob --on 2026-01-06', 3, 'error: no unit Z101')


@pytest.mark.feature("S03")
def test_move_in_unknown_tenant(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in A101 zed --on 2026-01-06', 3, 'error: no tenant zed')


@pytest.mark.feature("S03")
def test_move_in_bad_plan(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in A101 ann --insurance gold --on 2026-01-06', 2, "error: unknown plan: 'gold'")


@pytest.mark.feature("S03")
def test_move_in_bad_day(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-in A101 ann --on 2026-02-30', 2, "error: bad day: '2026-02-30'")


@pytest.mark.feature("S03")
def test_move_out(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'move-out 1 --on 2026-03-02', 0, ['lease 1 ended on 2026-03-02'])


@pytest.mark.feature("S03")
def test_move_out_twice(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-03-02'], 'move-out 1 --on 2026-03-03', 4, 'error: lease 1 already ended on 2026-03-02')


@pytest.mark.feature("S03")
def test_move_out_before_start(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'move-out 1 --on 2026-01-04', 4, 'error: lease 1 starts on 2026-01-05')


@pytest.mark.feature("S03")
def test_move_out_missing(case):
    # seed: tests/test_leases.py
    case('desk', [], 'move-out 9 --on 2026-01-04', 3, 'error: no lease 9')


@pytest.mark.feature("S03")
def test_move_out_names_waiter(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'waitlist-add bob S --on 2026-01-06'], 'move-out 1 --on 2026-02-02', 0, ['lease 1 ended on 2026-02-02', 'waitlist: bob is next for S'])


@pytest.mark.feature("S03")
def test_unit_free_after_move_out(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-02-02'], 'units --available', 0, ['A101 | S | 5x5 | standard | 45.00 | available', 'A102 | M | 5x10 | standard | 89.00 | available', 'B201 | L | 10x10 | climate | 139.00 | available', 'C301 | XL | 10x20 | standard | 210.00 | available'])


@pytest.mark.feature("S03")
def test_leases_open(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-in A102 bob --on 2026-01-06', 'move-out 1 --on 2026-02-02'], 'leases --open', 0, ['2 | A102 | bob | 2026-01-06 | open | 89.00'])


@pytest.mark.feature("S03")
def test_leases_none(case):
    # seed: tests/test_leases.py
    case('desk', [], 'leases', 0, ['no leases'])


@pytest.mark.feature("S03")
def test_plans(case):
    # seed: tests/test_leases.py
    case('empty', [], 'plans', 0, ['p2000 | covers 2000.00 | 9.00 a month', 'p5000 | covers 5000.00 | 15.00 a month', 'p10000 | covers 10000.00 | 24.00 a month'])


@pytest.mark.feature("S03")
def test_insurance_change(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'insurance 1 p2000 --on 2026-01-20', 0, ['lease 1 insurance p2000'])


@pytest.mark.feature("S03")
def test_insurance_next_invoice(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'insurance 1 p2000 --on 2026-01-20', 'bill --month 2026-02'], 'invoice 2', 0, ['invoice 2 | ann | A101 | 2026-02 | due 2026-02-01', 'rent | 45.00', 'insurance | 9.00', 'total | 54.00', 'paid | 0.00', 'balance | 54.00'])


@pytest.mark.feature("S03")
def test_insurance_ended_lease(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-01-20'], 'insurance 1 p2000 --on 2026-01-21', 4, 'error: lease 1 has ended')


@pytest.mark.feature("S03")
def test_raise_rate(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05'], 'raise-rate 1 50 --notice 2026-01-10', 0, ['lease 1 rate 50.00 from 2026-03-01'])


@pytest.mark.feature("S03")
def test_raise_rate_effective_on_first(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05'], 'raise-rate 1 50 --notice 2026-01-02', 0, ['lease 1 rate 50.00 from 2026-02-01'])


@pytest.mark.feature("S03")
def test_raise_rate_not_higher(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05'], 'raise-rate 1 45 --notice 2026-01-10', 4, 'error: new rate must be above 45.00')


@pytest.mark.feature("S03")
def test_raise_rate_twice_in_year(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05', 'raise-rate 1 50 --notice 2025-03-10'], 'raise-rate 1 55 --notice 2026-01-10', 4, 'error: lease 1 had an increase effective 2025-05-01')


@pytest.mark.feature("S03")
def test_rate_history(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05', 'raise-rate 1 50 --notice 2025-03-10'], 'rate-history 1', 0, ['2025-01-05 | 45.00 | move-in', '2025-05-01 | 50.00 | notice 2025-03-10'])


@pytest.mark.feature("S03")
def test_raised_rate_billed(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2025-01-05', 'raise-rate 1 50 --notice 2025-03-10', 'bill --month 2025-04', 'bill --month 2025-05'], 'invoices ann', 0, ['1 | 2025-01 | A101 | due 2025-01-05 | 59.19 | balance 59.19', '2 | 2025-04 | A101 | due 2025-04-01 | 45.00 | balance 45.00', '3 | 2025-05 | A101 | due 2025-05-01 | 50.00 | balance 50.00'])


@pytest.mark.feature("S03")
def test_fixture_open_leases(case):
    # seed: tests/test_leases.py
    case('fixture', [], 'leases --open', 0, ['1 | C303 | ada-abbot | 2025-01-02 | open | 165.00', '3 | C309 | cora-cole | 2025-01-05 | open | 210.00', '7 | B216 | gus-grant | 2025-01-11 | open | 85.00', '8 | C308 | hana-hale | 2025-01-12 | open | 165.00', '10 | B213 | jun-judd | 2025-01-16 | open | 85.00', '12 | A117 | lena-lowe | 2025-01-19 | open | 75.00', '13 | C301 | milo-marsh | 2025-01-22 | open | 165.00', '15 | B215 | otto-oakes | 2025-01-26 | open | 85.00', '17 | C315 | quin-quill | 2025-01-29 | open | 295.00', '18 | B210 | rosa-reyes | 2025-01-30 | open | 125.00', '19 | B206 | saul-shaw | 2025-01-31 | open | 125.00', '21 | A115 | uma-abbot | 2025-02-03 | open | 75.00', '22 | C314 | vic-brook | 2025-02-04 | open | 210.00', '26 | A107 | zane-ford | 2025-02-14 | open | 45.00', '28 | C307 | bea-hale | 2025-02-22 | open | 165.00', '29 | C312 | cyd-irwin | 2025-02-23 | open | 210.00', '34 | B207 | hugo-nash | 2025-03-28 | open | 125.00', '35 | A112 | iris-oakes | 2025-03-29 | open | 75.00', '36 | C311 | jory-pryce | 2025-04-08 | open | 210.00', '38 | B208 | lou-reyes | 2025-04-11 | open | 125.00', '41 | C304 | oona-abbot | 2025-04-18 | open | 165.00', '45 | B214 | sid-dunn | 2025-04-29 | open | 85.00', '47 | A110 | tali-ellis | 2025-05-17 | open | 75.00', '48 | B201 | ugo-ford | 2025-05-18 | open | 125.00', '49 | A101 | vera-grant | 2025-05-31 | open | 45.00', '50 | B211 | will-hale | 2025-06-03 | open | 125.00', '53 | A116 | mae-shaw | 2025-09-21 | open | 89.00', '54 | B202 | dora-judd | 2025-10-02 | open | 139.00', '55 | C317 | abel-grant | 2025-10-04 | open | 295.00', '56 | A108 | kai-keane | 2025-10-05 | open | 45.00', '58 | A102 | nora-nash | 2025-11-08 | open | 45.00', '59 | B217 | gia-marsh | 2025-11-22 | open | 89.00', '61 | B212 | yara-ellis | 2025-12-19 | open | 139.00', '62 | C310 | eli-ellis | 2026-01-02 | open | 210.00', '63 | A114 | pete-brook | 2026-01-18 | open | 89.00'])


@pytest.mark.feature("S03")
def test_fixture_rate_history(case):
    # seed: tests/test_leases.py
    case('fixture', [], 'rate-history 1', 0, ['2025-01-02 | 165.00 | move-in'])


@pytest.mark.feature("S03")
def test_waitlist_taken_off_on_move_in(case):
    # seed: tests/test_leases.py
    case('desk', ['waitlist-add ann S --on 2026-01-02', 'waitlist-add bob S --on 2026-01-03', 'move-in A101 ann --on 2026-01-05'], 'waitlist', 0, ['S | 1 | bob | since 2026-01-03'])


@pytest.mark.feature("S03", "T04")
def test_agreement(case):
    # seed: tests/test_leases.py
    # rule: T04.R1
    case('desk', ['move-in A101 ann --insurance p2000 --on 2026-01-05'], 'agreement 1', 0, ['Lockbay Self Storage', 'rental agreement for lease 1', 'tenant | Ann Archer (ann)', 'unit | A101 (S, 5x5)', 'start | 2026-01-05', 'monthly rent | 45.00', 'protection plan | p2000', 'gate code | 100001', 'Rent is due on the 1st of each month.', "A late fee of 15% of the month's rent, at least 15.00, is charged when rent is more than 7 days late.", 'Gate access is suspended when rent is more than 30 days late.'])


@pytest.mark.feature("S03")
def test_quote(case):
    # seed: tests/test_leases.py
    case('desk', [], 'quote A102 --on 2026-01-17', 0, ['quote for A102 from 2026-01-17', 'rent | 43.06', 'admin fee | 20.00', 'due at move-in | 63.06', 'then monthly | 89.00'])


@pytest.mark.feature("S03")
def test_move_out_reason(case):
    # seed: tests/test_leases.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-02-02'], "move-out-reason 1 'moving away' --on 2026-02-02", 0, ['lease 1: moving away'])
