"""Seed behaviour: units. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S01")
def test_add_unit(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit A101 5x5 45 --on 2026-01-01', 0, ['unit A101 added (S, 5x5)'])


@pytest.mark.feature("S01")
def test_add_unit_lowercase_id(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit b12 10x10 139.5 --climate --on 2026-01-01', 0, ['unit B12 added (L, 10x10)'])


@pytest.mark.feature("S01")
def test_add_unit_bad_id(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit 101 5x5 45', 2, "error: bad unit id: '101'")


@pytest.mark.feature("S01")
def test_add_unit_bad_dims(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit A101 5by5 45', 2, "error: bad dimensions: '5by5'")


@pytest.mark.feature("S01")
def test_add_unit_dims_range(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit A101 0x5 45', 2, "error: dimensions out of range: '0x5'")


@pytest.mark.feature("S01")
def test_add_unit_bad_rate(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit A101 5x5 4.555', 2, "error: bad amount: '4.555'")


@pytest.mark.feature("S01")
def test_add_unit_zero_rate(case):
    # seed: tests/test_units.py
    case('empty', [], 'add-unit A101 5x5 0', 2, 'error: amount must be more than 0')


@pytest.mark.feature("S01")
def test_add_unit_twice(case):
    # seed: tests/test_units.py
    case('desk', [], 'add-unit A101 5x5 45 --on 2026-01-02', 4, 'error: unit A101 already exists')


@pytest.mark.feature("S01")
def test_size_class_5x9(case):
    # seed: tests/test_units.py
    case('empty', ['add-unit A101 5x9 50 --on 2026-01-01'], 'units', 0, ['A101 | S | 5x9 | standard | 50.00 | available'])


@pytest.mark.feature("S01")
def test_size_class_5x10(case):
    # seed: tests/test_units.py
    case('empty', ['add-unit A101 5x10 50 --on 2026-01-01'], 'units', 0, ['A101 | M | 5x10 | standard | 50.00 | available'])


@pytest.mark.feature("S01")
def test_size_class_10x19(case):
    # seed: tests/test_units.py
    case('empty', ['add-unit A101 10x19 50 --on 2026-01-01'], 'units', 0, ['A101 | L | 10x19 | standard | 50.00 | available'])


@pytest.mark.feature("S01")
def test_size_class_10x20(case):
    # seed: tests/test_units.py
    case('empty', ['add-unit A101 10x20 50 --on 2026-01-01'], 'units', 0, ['A101 | XL | 10x20 | standard | 50.00 | available'])


@pytest.mark.feature("S01")
def test_size_class_7x7(case):
    # seed: tests/test_units.py
    case('empty', ['add-unit A101 7x7 50 --on 2026-01-01'], 'units', 0, ['A101 | S | 7x7 | standard | 50.00 | available'])


@pytest.mark.feature("S01")
def test_units_list(case):
    # seed: tests/test_units.py
    case('desk', [], 'units', 0, ['A101 | S | 5x5 | standard | 45.00 | available', 'A102 | M | 5x10 | standard | 89.00 | available', 'B201 | L | 10x10 | climate | 139.00 | available', 'C301 | XL | 10x20 | standard | 210.00 | available'])


@pytest.mark.feature("S01")
def test_units_size_filter(case):
    # seed: tests/test_units.py
    case('desk', [], 'units --size m', 0, ['A102 | M | 5x10 | standard | 89.00 | available'])


@pytest.mark.feature("S01")
def test_units_bad_size(case):
    # seed: tests/test_units.py
    case('desk', [], 'units --size XXL', 2, "error: bad size class: 'XXL'")


@pytest.mark.feature("S01")
def test_units_climate(case):
    # seed: tests/test_units.py
    case('desk', [], 'units --climate', 0, ['B201 | L | 10x10 | climate | 139.00 | available'])


@pytest.mark.feature("S01")
def test_units_available(case):
    # seed: tests/test_units.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'units --available', 0, ['A102 | M | 5x10 | standard | 89.00 | available', 'B201 | L | 10x10 | climate | 139.00 | available', 'C301 | XL | 10x20 | standard | 210.00 | available'])


@pytest.mark.feature("S01")
def test_units_empty(case):
    # seed: tests/test_units.py
    case('empty', [], 'units', 0, ['no units'])


@pytest.mark.feature("S01")
def test_unit_show(case):
    # seed: tests/test_units.py
    case('desk', ['move-in A102 bob --on 2026-01-05'], 'unit A102', 0, ['A102 | M | 5x10 | standard | 89.00 | occupied', 'lease 1 | bob | since 2026-01-05'])


@pytest.mark.feature("S01")
def test_unit_missing(case):
    # seed: tests/test_units.py
    case('desk', [], 'unit Z999', 3, 'error: no unit Z999')


@pytest.mark.feature("S01")
def test_set_rate(case):
    # seed: tests/test_units.py
    case('desk', [], 'set-rate A101 49 --on 2026-02-01', 0, ['unit A101 rate 49.00'])


@pytest.mark.feature("S01")
def test_set_rate_keeps_lease_rate(case):
    # seed: tests/test_units.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'set-rate A101 49 --on 2026-01-20'], 'leases', 0, ['1 | A101 | ann | 2026-01-05 | open | 45.00'])


@pytest.mark.feature("S01")
def test_fixture_units_available(case):
    # seed: tests/test_units.py
    case('fixture', [], 'units --available', 0, ['A103 | S | 5x5 | standard | 45.00 | available', 'A104 | S | 5x5 | standard | 45.00 | available', 'A105 | S | 5x5 | standard | 45.00 | available', 'A106 | S | 5x5 | standard | 45.00 | available', 'A109 | M | 5x10 | standard | 89.00 | available', 'A111 | M | 5x10 | standard | 89.00 | available', 'A113 | M | 5x10 | standard | 89.00 | available', 'A118 | M | 5x10 | standard | 89.00 | available', 'B203 | L | 10x10 | climate | 139.00 | available', 'B204 | L | 10x10 | climate | 139.00 | available', 'B205 | L | 10x10 | climate | 139.00 | available', 'B209 | L | 10x10 | climate | 139.00 | available', 'B218 | M | 5x10 | climate | 89.00 | available', 'C302 | L | 10x15 | standard | 165.00 | available', 'C305 | L | 10x15 | standard | 165.00 | available', 'C306 | L | 10x15 | standard | 165.00 | available', 'C313 | XL | 10x20 | standard | 210.00 | available', 'C316 | XL | 10x30 | standard | 295.00 | available'])


@pytest.mark.feature("S01")
def test_fixture_unit_C315(case):
    # seed: tests/test_units.py
    case('fixture', [], 'unit C315', 0, ['C315 | XL | 10x30 | standard | 295.00 | occupied', 'lease 17 | quin-quill | since 2025-01-29'])


@pytest.mark.feature("S01")
def test_unit_mix(case):
    # seed: tests/test_units.py
    case('fixture', [], 'unit-mix', 0, ['S | standard | 8 units | 200 sq ft | avg 45.00', 'M | standard | 10 units | 500 sq ft | avg 89.00', 'M | climate | 6 units | 300 sq ft | avg 89.00', 'L | standard | 8 units | 1200 sq ft | avg 165.00', 'L | climate | 12 units | 1200 sq ft | avg 139.00', 'XL | standard | 9 units | 2100 sq ft | avg 238.33'])


@pytest.mark.feature("S01")
def test_work_order(case):
    # seed: tests/test_units.py
    case('desk', [], "work-order A101 'door sticks' --on 2026-01-03", 0, ['work order 1 opened for A101'])


@pytest.mark.feature("S01")
def test_work_orders_open(case):
    # seed: tests/test_units.py
    case('desk', ["work-order A101 'door sticks' --on 2026-01-03", "work-order A102 'light out' --on 2026-01-04", 'close-work-order 1 --on 2026-01-05'], 'work-orders --open', 0, ['2 | A102 | 2026-01-04 | open | light out'])


@pytest.mark.feature("S01")
def test_work_order_close_twice(case):
    # seed: tests/test_units.py
    case('desk', ["work-order A101 'door sticks' --on 2026-01-03", 'close-work-order 1 --on 2026-01-05'], 'close-work-order 1 --on 2026-01-06', 4, 'error: work order 1 was closed on 2026-01-05')


@pytest.mark.feature("S01")
def test_fixture_work_orders(case):
    # seed: tests/test_units.py
    case('fixture', [], 'work-orders', 0, ['1 | B211 | 2025-05-24 | closed 2025-06-28 | damage found at move-out', '2 | A103 | 2025-07-14 | closed 2025-09-28 | damage found at move-out', '3 | A113 | 2025-07-29 | closed 2025-09-28 | door sticks', '4 | B212 | 2025-10-21 | closed 2025-12-28 | door sticks', '5 | A114 | 2025-12-12 | closed 2025-12-28 | damage found at move-out', '6 | B204 | 2026-03-01 | open | door sticks'])


@pytest.mark.feature("S01")
def test_pricing_advice(case):
    # seed: tests/test_units.py
    case('fixture', [], 'rate-advice', 0, ['S | 50% | lower | 42.75', 'M | 68% | lower | 84.55', 'L | 65% | lower | 141.93', 'XL | 77% | hold | 238.33'])


@pytest.mark.feature("S01")
def test_find_units_feature(case):
    # seed: tests/test_units.py
    case('fixture', [], 'find-units --feature drive-up', 0, ['C302 | L | 165.00 | drive-up, ground-floor', 'C305 | L | 165.00 | drive-up, ground-floor', 'C306 | L | 165.00 | drive-up, ground-floor', 'C313 | XL | 210.00 | drive-up, ground-floor', 'C316 | XL | 295.00 | drive-up, ground-floor'])
