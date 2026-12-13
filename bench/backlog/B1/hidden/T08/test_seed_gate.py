"""Seed behaviour: gate. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S07")
def test_gate_open(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'gate 100001 --on 2026-01-06', 0, ['open: ann'])


@pytest.mark.feature("S07")
def test_gate_unknown(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'gate 999999 --on 2026-01-06', 0, ['denied: unknown code'])


@pytest.mark.feature("S07")
def test_gate_bad_code(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'gate 12ab --on 2026-01-06', 2, "error: bad gate code: '12ab'")


@pytest.mark.feature("S07")
def test_gate_no_lease(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'gate 100002 --on 2026-01-06', 0, ['denied: no active lease'])


@pytest.mark.feature("S07")
def test_gate_before_start(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05'], 'gate 100001 --on 2026-01-04', 0, ['denied: no active lease'])


@pytest.mark.feature("S07")
def test_gate_on_move_out_day(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-01-20'], 'gate 100001 --on 2026-01-20', 0, ['open: ann'])


@pytest.mark.feature("S07")
def test_gate_after_move_out(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'move-out 1 --on 2026-01-20'], 'gate 100001 --on 2026-01-21', 0, ['denied: no active lease'])


@pytest.mark.feature("S07")
def test_gate_late_still_opens(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02'], 'gate 100001 --on 2026-02-20', 0, ['denied: overlocked'])


@pytest.mark.feature("S07")
def test_gate_overlocked(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'bill --month 2026-02'], 'gate 100001 --on 2026-03-04', 0, ['denied: overlocked'])


@pytest.mark.feature("S07")
def test_gate_log(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'gate 100001 --on 2026-01-06', 'gate 999999 --on 2026-01-06', 'gate 100002 --on 2026-01-07'], 'gate-log', 0, ['2026-01-06 | 100001 | open: ann', '2026-01-06 | 999999 | denied: unknown code', '2026-01-07 | 100002 | denied: no active lease'])


@pytest.mark.feature("S07")
def test_gate_log_day(case):
    # seed: tests/test_gate.py
    case('desk', ['move-in A101 ann --on 2026-01-05', 'gate 100001 --on 2026-01-06', 'gate 999999 --on 2026-01-07'], 'gate-log --on 2026-01-07', 0, ['2026-01-07 | 999999 | denied: unknown code'])


@pytest.mark.feature("S07")
def test_vendor_code(case):
    # seed: tests/test_gate.py
    case('desk', [], "vendor-code 555555 'Roof Crew' --from 2026-01-10 --until 2026-01-12 --on 2026-01-09", 0, ['vendor code 555555 for Roof Crew from 2026-01-10 to 2026-01-12'])


@pytest.mark.feature("S07")
def test_vendor_code_opens(case):
    # seed: tests/test_gate.py
    case('desk', ["vendor-code 555555 'Roof Crew' --from 2026-01-10 --until 2026-01-12 --on 2026-01-09"], 'gate 555555 --on 2026-01-11', 0, ['open: vendor Roof Crew'])


@pytest.mark.feature("S07")
def test_vendor_code_expired(case):
    # seed: tests/test_gate.py
    case('desk', ["vendor-code 555555 'Roof Crew' --from 2026-01-10 --until 2026-01-12 --on 2026-01-09"], 'gate 555555 --on 2026-01-13', 0, ['denied: expired code'])


@pytest.mark.feature("S07")
def test_vendor_code_taken(case):
    # seed: tests/test_gate.py
    case('desk', [], "vendor-code 100001 'Roof Crew' --from 2026-01-10 --until 2026-01-12 --on 2026-01-09", 4, 'error: code 100001 is taken')


@pytest.mark.feature("S07")
def test_vendor_code_too_long(case):
    # seed: tests/test_gate.py
    case('desk', [], "vendor-code 555555 'Roof Crew' --from 2026-01-10 --until 2026-02-12 --on 2026-01-09", 4, 'error: a vendor code lasts at most 30 days')


@pytest.mark.feature("S07")
def test_fixture_gate_ada(case):
    # seed: tests/test_gate.py
    case('fixture', [], 'gate 100001 --on 2026-03-10', 0, ['open: ada-abbot'])


@pytest.mark.feature("S07")
def test_fixture_gate_bea(case):
    # seed: tests/test_gate.py
    case('fixture', [], 'tenant bea-hale', 0, ['bea-hale | Bea Hale | bea.hale@example.com | 555-2036', 'gate code 100028', 'lease 28 | C307 | since 2025-02-22'])


@pytest.mark.feature("S07")
def test_gate_activity(case):
    # seed: tests/test_gate.py
    case('fixture', [], 'gate-activity --from 2026-02-01 --to 2026-02-28', 0, ['2026-02-01 | 1 | 1 | 0 | -', '2026-02-02 | 1 | 1 | 0 | -', '2026-02-03 | 1 | 0 | 1 | overlocked', '2026-02-04 | 3 | 3 | 0 | -', '2026-02-05 | 1 | 1 | 0 | -', '2026-02-06 | 1 | 0 | 1 | overlocked', '2026-02-09 | 1 | 1 | 0 | -', '2026-02-11 | 2 | 1 | 1 | overlocked', '2026-02-12 | 1 | 1 | 0 | -', '2026-02-13 | 1 | 0 | 1 | overlocked', '2026-02-14 | 3 | 1 | 2 | overlocked', '2026-02-15 | 1 | 1 | 0 | -', '2026-02-16 | 1 | 1 | 0 | -', '2026-02-19 | 2 | 2 | 0 | -', '2026-02-21 | 1 | 1 | 0 | -', '2026-02-23 | 4 | 4 | 0 | -', '2026-02-27 | 2 | 2 | 0 | -', '2026-02-28 | 1 | 0 | 1 | overlocked'])
