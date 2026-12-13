"""T15 notices from tenants who owe."""
import pytest


@pytest.mark.feature("T06", "T15")
def test_notice_with_overdue_invoice_warns(desk):
    # rule: T15.R1
    # rule: T06.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    assert desk.ok("give-notice 1 --on 2026-01-06") == ["lease 1: notice given on 2026-01-06, moving out on 2026-01-31",
                                                        "warning: ann owes 59.19 overdue"]
    assert desk.ok("notices --on 2026-01-06") == ["1 | A101 | ann | 2026-01-31"]


@pytest.mark.feature("T15")
def test_warning_counts_only_overdue(desk):
    # rule: T15.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 20 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("give-notice 1 --on 2026-01-25")[1] == "warning: ann owes 39.19 overdue"


@pytest.mark.feature("T15")
def test_no_warning_when_nothing_overdue(desk):
    # rule: T15.R1
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    desk.ok("bill --month 2026-02")
    assert desk.ok("give-notice 1 --on 2026-02-01") == ["lease 1: notice given on 2026-02-01, moving out on 2026-02-28"]


@pytest.mark.feature("T15")
def test_fixture_tenant_who_owes_gives_notice(fixture):
    # rule: T15.R1
    lease = fixture.ok("leases --open")
    line = next(l for l in lease if "| bea-hale |" in l)
    lease_id = line.split(" | ")[0]
    out = fixture.ok(f"give-notice {lease_id} --on 2026-03-10")
    assert out[1] == "warning: bea-hale owes 982.50 overdue"
