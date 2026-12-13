"""T06 notice to vacate."""
import pytest


@pytest.mark.feature("T06")
def test_give_notice(desk):
    # rule: T06.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    assert desk.ok("give-notice 1 --on 2026-01-25") == ["lease 1: notice given on 2026-01-25, moving out on 2026-02-28"]


@pytest.mark.feature("T06")
def test_planned_day_same_month(desk):
    # rule: T06.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    assert desk.ok("give-notice 1 --on 2026-01-21") == ["lease 1: notice given on 2026-01-21, moving out on 2026-01-31"]


@pytest.mark.feature("T06")
def test_planned_day_month_boundary(desk):
    # rule: T06.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    assert desk.ok("give-notice 1 --on 2026-01-22") == ["lease 1: notice given on 2026-01-22, moving out on 2026-02-28"]


@pytest.mark.feature("T06")
def test_notice_refused_with_overdue_invoice(desk):
    # rule: T06.R2
    desk.ok("move-in A101 ann --on 2026-01-05")
    assert desk.fails("give-notice 1 --on 2026-01-06", 4) == "error: ann has overdue invoices"
    assert desk.ok("notices --on 2026-01-06") == ["no notices"]


@pytest.mark.feature("T06")
def test_invoice_due_on_the_day_is_not_overdue(desk):
    # rule: T06.R2
    desk.ok("move-in A101 ann --on 2026-01-05")
    assert desk.ok("give-notice 1 --on 2026-01-05") == ["lease 1: notice given on 2026-01-05, moving out on 2026-01-31"]


@pytest.mark.feature("T06")
def test_one_notice_per_lease(desk):
    # rule: T06.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("give-notice 1 --on 2026-01-05")
    desk.fails("give-notice 1 --on 2026-01-05", 4)


@pytest.mark.feature("T06")
def test_no_notice_on_ended_or_unknown_lease(desk):
    # rule: T06.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    desk.ok("move-out 1 --on 2026-01-10")
    desk.fails("give-notice 1 --on 2026-01-12", 4)
    desk.fails("give-notice 9 --on 2026-01-12", 3)


@pytest.mark.feature("T06")
def test_notices_listing(desk):
    # rule: T06.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("move-in A102 bob --on 2026-01-05")
    desk.ok("move-in C301 cy --on 2026-01-05")
    desk.ok("pay bob 97.52 --on 2026-01-05")
    desk.ok("give-notice 3 --on 2026-01-05")
    desk.ok("give-notice 2 --on 2026-01-25")
    desk.ok("give-notice 1 --on 2026-01-05")
    assert desk.ok("notices --on 2026-01-06") == ["1 | A101 | ann | 2026-01-31", "3 | C301 | cy | 2026-01-31",
                                                  "2 | A102 | bob | 2026-02-28"]
    assert desk.ok("notices --on 2026-02-01") == ["2 | A102 | bob | 2026-02-28"]


@pytest.mark.feature("T06")
def test_notices_leave_out_ended_leases(desk):
    # rule: T06.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("give-notice 1 --on 2026-01-05")
    desk.ok("move-out 1 --on 2026-01-20")
    assert desk.ok("notices --on 2026-01-21") == ["no notices"]


@pytest.mark.feature("T06")
def test_no_billing_after_planned_move_out(desk):
    # rule: T06.R5
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("move-in A102 bob --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    desk.ok("give-notice 1 --on 2026-01-25")
    assert desk.ok("bill --month 2026-02") == ["billed 2 invoices for 2026-02 (134.00)"]
    assert desk.ok("bill --month 2026-03") == ["billed 1 invoice for 2026-03 (89.00)"]
