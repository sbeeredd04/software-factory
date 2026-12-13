"""Seed behaviour: waitlist_leads. Golden cases run through the command line."""
import pytest


@pytest.mark.feature("S09")
def test_waitlist_add(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', [], 'waitlist-add ann m --on 2026-01-02', 0, ['ann is number 1 for M'])


@pytest.mark.feature("S09")
def test_waitlist_twice(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ['waitlist-add ann M --on 2026-01-02'], 'waitlist-add ann M --on 2026-01-03', 4, 'error: ann is already waiting for M')


@pytest.mark.feature("S09")
def test_waitlist_order(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ['waitlist-add bob L --on 2026-01-03', 'waitlist-add ann L --on 2026-01-02', 'waitlist-add cy S --on 2026-01-01'], 'waitlist', 0, ['S | 1 | cy | since 2026-01-01', 'L | 1 | ann | since 2026-01-02', 'L | 2 | bob | since 2026-01-03'])


@pytest.mark.feature("S09")
def test_waitlist_size(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ['waitlist-add bob L --on 2026-01-03', 'waitlist-add ann L --on 2026-01-02'], 'waitlist L', 0, ['L | 1 | ann | since 2026-01-02', 'L | 2 | bob | since 2026-01-03'])


@pytest.mark.feature("S09")
def test_waitlist_remove(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ['waitlist-add bob L --on 2026-01-03'], 'waitlist-remove bob L --on 2026-01-04', 0, ['bob removed from L'])


@pytest.mark.feature("S09")
def test_waitlist_remove_missing(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', [], 'waitlist-remove bob L --on 2026-01-04', 3, 'error: bob is not waiting for L')


@pytest.mark.feature("S09")
def test_lead(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', [], "lead 'Dana Doe' dana@example.com web --on 2026-01-02", 0, ['lead 1 added'])


@pytest.mark.feature("S09")
def test_leads(case):
    # seed: tests/test_waitlist_leads.py
    case('fixture', [], 'leads', 0, ['1 | Gale Storm | web | M | 2025-07-15 | open', '2 | Hal Moon | phone | - | 2025-07-15 | open'])


@pytest.mark.feature("S09")
def test_conversion(case):
    # seed: tests/test_waitlist_leads.py
    case('fixture', [], 'conversion --month 2025-07', 0, ['phone | 0 of 1 | 0%', 'web | 0 of 1 | 0%', 'all | 0 of 2 | 0%'])


@pytest.mark.feature("S09")
def test_referral_lead_converted(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ["lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-02"], 'convert-lead 1 dana --on 2026-01-05', 0, ['lead 1 converted', 'tenant dana added with gate code 100004', 'referral credit 25.00 to ann'])


@pytest.mark.feature("S09")
def test_referral_credit(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ["lead 'Dana Doe' dana@example.com referral --referrer ann --on 2026-01-02", 'convert-lead 1 dana --on 2026-01-05'], 'balance ann', 0, ['ann has credit 25.00'])


@pytest.mark.feature("S09")
def test_lose_lead(case):
    # seed: tests/test_waitlist_leads.py
    case('desk', ["lead 'Dana Doe' dana@example.com web --on 2026-01-02"], 'lose-lead 1 --on 2026-01-05', 0, ['lead 1 lost'])
