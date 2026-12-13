"""Seed behaviour: reports. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S10")
def test_occupancy(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'occupancy', 0, ['S | 4 of 8 occupied | 50%', 'M | 11 of 16 occupied | 68%', 'L | 13 of 20 occupied | 65%', 'XL | 7 of 9 occupied | 77%', 'all | 35 of 53 occupied | 66%'])


@pytest.mark.feature("S10")
def test_vacancy(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'vacancy --on 2026-03-10', 0, ['A118 | M | 432 days', 'A111 | M | 312 days', 'B205 | L | 230 days', 'C313 | XL | 208 days', 'A104 | S | 173 days', 'B204 | L | 140 days', 'A106 | S | 121 days', 'C305 | L | 108 days', 'A109 | M | 76 days', 'A113 | M | 47 days', 'B218 | M | 34 days', 'C306 | L | 31 days', 'A103 | S | 19 days', 'C302 | L | 14 days', 'A105 | S | 12 days', 'B209 | L | 4 days', 'B203 | L | 3 days', 'C316 | XL | 0 days'])


@pytest.mark.feature("S10")
def test_activity(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'activity --month 2026-02', 0, ['2026-02-04 | move-out | B218 | dev-dunn', '2026-02-07 | move-out | C306 | flo-lowe', '2026-02-19 | move-out | A103 | ivo-irwin', '2026-02-24 | move-out | C302 | ben-brook', '2026-02-26 | move-out | A105 | wren-cole', 'net | -5'])


@pytest.mark.feature("S10")
def test_daily_close(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'daily-close --on 2026-02-02', 0, ['payments card | 981.00', 'payments cash | 139.00', 'payments check | 105.00', 'total | 1225.00'])


@pytest.mark.feature("S10")
def test_concessions(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'concessions --month 2025-03', 0, ['OPEN25 | 2 invoices | 3.64', 'total | 3.64'])


@pytest.mark.feature("S10")
def test_insurance_uptake(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'insurance-uptake', 0, ['p2000 | 10', 'p5000 | 6', 'p10000 | 6', 'none | 13', 'uptake | 62%'])


@pytest.mark.feature("S10")
def test_stays(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'stays --on 2026-03-10', 0, ['ended | 28 leases | avg 205 days', 'open | 35 leases | avg 308 days'])


@pytest.mark.feature("S10")
def test_rate_gap(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'rate-gap', 0, ['12 | A117 | lena-lowe | 75.00 | 89.00 | 14.00', '18 | B210 | rosa-reyes | 125.00 | 139.00 | 14.00', '19 | B206 | saul-shaw | 125.00 | 139.00 | 14.00', '21 | A115 | uma-abbot | 75.00 | 89.00 | 14.00', '34 | B207 | hugo-nash | 125.00 | 139.00 | 14.00', '35 | A112 | iris-oakes | 75.00 | 89.00 | 14.00', '38 | B208 | lou-reyes | 125.00 | 139.00 | 14.00', '47 | A110 | tali-ellis | 75.00 | 89.00 | 14.00', '48 | B201 | ugo-ford | 125.00 | 139.00 | 14.00', '50 | B211 | will-hale | 125.00 | 139.00 | 14.00', '7 | B216 | gus-grant | 85.00 | 89.00 | 4.00', '10 | B213 | jun-judd | 85.00 | 89.00 | 4.00', '15 | B215 | otto-oakes | 85.00 | 89.00 | 4.00', '45 | B214 | sid-dunn | 85.00 | 89.00 | 4.00', 'total | 156.00'])


@pytest.mark.feature("S10")
def test_month_close(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'month-close --month 2026-02', 0, ['billed | 6178.50', 'collected | 5719.20', 'refunded | 0.00', 'written off | 0.00', 'deposited | 2758.01', 'credit held | 25.00'])


@pytest.mark.feature("S10")
def test_unit_history(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'unit-history C303 --on 2026-03-10', 0, ['lease 1 | ada-abbot | 2025-01-02 | open | 433 days | 2808.99', 'total | 433 days | 2808.99'])


@pytest.mark.feature("S10")
def test_tenant_card(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'tenant-card ada-abbot --on 2026-03-10', 0, ['ada-abbot | Ada Abbot', 'email | ada.abbot@example.com', 'phone | 555-1037', 'lease 1 | C303 | since 2025-01-02', 'balance | 0.00', 'standing | current', 'notes | 1', 'letters | 0'])


@pytest.mark.feature("S10")
def test_revenue_by_size(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'revenue-by-size --month 2026-02', 0, ['S | 6 | 313.00', 'M | 12 | 1184.00', 'L | 17 | 2653.50', 'XL | 8 | 2028.00', 'all | 43 | 6178.50'])


@pytest.mark.feature("S10")
def test_retention(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'retention --on 2026-03-10', 0, ['month | moved in | 3 months | 6 months | 12 months', '2025-01 | 19 | 19 | 16 | 13', '2025-02 | 13 | 12 | 10 | 6', '2025-03 | 3 | 3 | 3 | -', '2025-04 | 10 | 9 | 8 | -', '2025-05 | 4 | 4 | 4 | -', '2025-06 | 1 | 1 | 1 | -', '2025-07 | 1 | 1 | 1 | -', '2025-09 | 2 | 2 | - | -', '2025-10 | 4 | 4 | - | -', '2025-11 | 2 | 2 | - | -', '2025-12 | 2 | - | - | -', '2026-01 | 2 | - | - | -'])


@pytest.mark.feature("S10")
def test_promo_performance(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'promo-performance', 0, ['FRIEND15 | 1 move-ins | 9.38 | 0 still here', 'OPEN25 | 23 move-ins | 383.01 | 8 still here', 'SPRING10 | 9 move-ins | 53.95 | 5 still here'])


@pytest.mark.feature("S10")
def test_rate_per_sqft(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'rate-per-sqft', 0, ['S | 8 units | 200 sqft | 1.80 per sqft | 45.00 to 45.00', 'M | 16 units | 800 sqft | 1.78 per sqft | 89.00 to 89.00', 'L | 20 units | 2400 sqft | 1.25 per sqft | 139.00 to 165.00', 'XL | 9 units | 2100 sqft | 1.02 per sqft | 210.00 to 295.00'])


@pytest.mark.feature("S10")
def test_stock_report(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'stock', 0, ['BOX-M | Moving box medium | 168 | 2.50 | 420.00', 'COVER-MAT | Mattress cover | 158 | 9.00 | 1422.00', 'LOCK-DISC | Disc lock | 171 | 14.99 | 2563.29', 'TAPE | Packing tape | 176 | 4.25 | 748.00', 'total | 5153.29'])


@pytest.mark.feature("S10")
def test_inactive_tenants(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'inactive-tenants --on 2026-03-10', 0, ['no inactive tenants'])


@pytest.mark.feature("S10")
def test_occupancy_trend(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'occupancy-trend --from 2026-02-01 --to 2026-02-07', 0, ['2026-02-01 | 43/53 | 81% | 5630.00', '2026-02-02 | 43/53 | 81% | 5630.00', '2026-02-03 | 43/53 | 81% | 5630.00', '2026-02-04 | 43/53 | 81% | 5630.00', '2026-02-05 | 42/53 | 79% | 5545.00', '2026-02-06 | 42/53 | 79% | 5545.00', '2026-02-07 | 42/53 | 79% | 5545.00'])


@pytest.mark.feature("S10")
def test_trial_balance(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'trial-balance --month 2026-02', 0, ['1000 cash | 5719.20 | 0.00', '1200 receivables | 6178.50 | 5694.20', '2100 customer credit | 0.00 | 25.00', '4000 rent income | 0.00 | 5630.00', '4100 protection plans | 0.00 | 387.00', '4200 fees | 0.00 | 161.50', 'total | 11897.70 | 11897.70 | balanced'])


@pytest.mark.feature("S10")
def test_retail_sales(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'retail-sales --month 2026-02', 0, ['BOX-M | 8 | 20.00', 'LOCK-DISC | 1 | 14.99', 'tax | 2.89', 'total | 37.88'])


@pytest.mark.feature("S10")
def test_occupancy_by_feature(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'occupancy-by-feature', 0, ['drive-up | 12 of 17 occupied | 70%', 'elevator | 13 of 18 occupied | 72%', 'ground-floor | 22 of 35 occupied | 62%'])


@pytest.mark.feature("S10")
def test_letters_report(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'letters-report --month 2026-02', 0, ['late notice | 12 letters | 12 tenants', 'overlock notice | 9 letters | 9 tenants', 'lien notice | 0 letters | 0 tenants'])


@pytest.mark.feature("S10")
def test_audit(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'audit', 0, ['2026-03-10 | inspection | lease 60 clean', '2026-03-10 | move-out | lease 60 C316', '2026-03-10 | payment | pete-brook 99.00 card', '2026-03-10 | payment | uma-abbot 109.00 check', '2026-03-10 | payment | jun-judd 95.00 card', '2026-03-09 | payment | milo-marsh 181.50 card', '2026-03-08 | payment | hugo-nash 152.50 cash', '2026-03-08 | payment | oona-abbot 10.19 card', '2026-03-07 | late-fee | invoice 615 10.00', '2026-03-07 | late-fee | invoice 614 21.00', '2026-03-07 | late-fee | invoice 605 12.50', '2026-03-07 | late-fee | invoice 602 10.00', '2026-03-07 | late-fee | invoice 601 10.00', '2026-03-07 | late-fee | invoice 600 16.50', '2026-03-07 | late-fee | invoice 597 21.00', '2026-03-07 | late-fee | invoice 596 10.00', '2026-03-07 | late-fee | invoice 595 12.50', '2026-03-07 | late-fee | invoice 592 16.50', '2026-03-07 | late-fee | invoice 589 10.00', '2026-03-07 | late-fee | invoice 585 10.00'])


@pytest.mark.feature("S10")
def test_revenue_jan(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'revenue --month 2026-01', 0, ['rent | 5663.42', 'insurance | 410.71', 'late fee | 179.82', 'admin fee | 40.00', 'billed | 6293.95', 'collected | 6145.56'])


@pytest.mark.feature("S10")
def test_payment_mix(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'payment-mix --month 2026-02', 0, ['card | 26 | 2961.19', 'check | 11 | 1774.26', 'cash | 7 | 983.75', 'total | 44 | 5719.20'])


@pytest.mark.feature("S10")
def test_anniversaries(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'anniversaries --month 2026-03', 0, ['35 | A112 | iris-oakes | 1 years | 75.00', '34 | B207 | hugo-nash | 1 years | 125.00'])


@pytest.mark.feature("S10")
def test_size_demand(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'size-demand', 0, ['L | 20 units | 7 available | 0 waiting', 'M | 16 units | 5 available | 0 waiting', 'S | 8 units | 4 available | 0 waiting', 'XL | 9 units | 2 available | 1 waiting'])


@pytest.mark.feature("S10")
def test_cohorts(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'cohorts --year 2025 --on 2026-03-10', 0, ['2025-01 | 19 moved in | 11 still here | 57%', '2025-02 | 13 moved in | 5 still here | 38%', '2025-03 | 3 moved in | 2 still here | 66%', '2025-04 | 10 moved in | 4 still here | 40%', '2025-05 | 4 moved in | 3 still here | 75%', '2025-06 | 1 moved in | 1 still here | 100%', '2025-07 | 1 moved in | 0 still here | 0%', '2025-09 | 2 moved in | 1 still here | 50%', '2025-10 | 4 moved in | 3 still here | 75%', '2025-11 | 2 moved in | 2 still here | 100%', '2025-12 | 2 moved in | 2 still here | 100%'])


@pytest.mark.feature("S10")
def test_top_balances(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'top-balances --on 2026-03-10 --limit 5', 0, ['bea-hale | Bea Hale | 982.50', 'jory-pryce | Jory Pryce | 693.00', 'hana-hale | Hana Hale | 544.50', 'eli-ellis | Eli Ellis | 480.00', 'oona-abbot | Oona Abbot | 363.00'])


@pytest.mark.feature("S10")
def test_turnover(case):
    # seed: tests/test_reports.py
    case('fixture', [], 'turnover --year 2025', 0, ['A103 | 1 out | 2 in', 'A104 | 1 out | 1 in', 'A106 | 1 out | 1 in', 'A108 | 1 out | 2 in', 'A109 | 1 out | 1 in', 'A111 | 1 out | 1 in', 'A114 | 1 out | 1 in', 'A116 | 1 out | 2 in', 'B204 | 1 out | 1 in', 'B205 | 1 out | 1 in', 'B208 | 1 out | 2 in', 'B211 | 1 out | 2 in', 'B212 | 1 out | 2 in', 'B217 | 1 out | 2 in', 'C305 | 1 out | 1 in', 'C306 | 1 out | 2 in', 'C313 | 1 out | 1 in', 'C316 | 1 out | 2 in', 'C317 | 1 out | 2 in', 'A101 | 0 out | 1 in', 'A102 | 0 out | 1 in', 'A105 | 0 out | 1 in', 'A107 | 0 out | 1 in', 'A110 | 0 out | 1 in', 'A112 | 0 out | 1 in', 'A113 | 0 out | 1 in', 'A115 | 0 out | 1 in', 'A117 | 0 out | 1 in', 'B201 | 0 out | 1 in', 'B202 | 0 out | 1 in', 'B203 | 0 out | 1 in', 'B206 | 0 out | 1 in', 'B207 | 0 out | 1 in', 'B209 | 0 out | 1 in', 'B210 | 0 out | 1 in', 'B213 | 0 out | 1 in', 'B214 | 0 out | 1 in', 'B215 | 0 out | 1 in', 'B216 | 0 out | 1 in', 'B218 | 0 out | 1 in', 'C301 | 0 out | 1 in', 'C302 | 0 out | 1 in', 'C303 | 0 out | 1 in', 'C304 | 0 out | 1 in', 'C307 | 0 out | 1 in', 'C308 | 0 out | 1 in', 'C309 | 0 out | 1 in', 'C311 | 0 out | 1 in', 'C312 | 0 out | 1 in', 'C314 | 0 out | 1 in', 'C315 | 0 out | 1 in'])
