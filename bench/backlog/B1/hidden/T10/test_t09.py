"""T09 failed autopay charges."""
import pytest


@pytest.mark.feature("T09")
def test_first_failure(desk):
    # rule: T09.R1
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    assert desk.ok("autopay-failed ann --on 2026-01-10") == ["autopay failure 1 for ann"]
    assert desk.ok("tenant ann")[-1] == "autopay card ending 4242"


@pytest.mark.feature("T09")
def test_failure_without_autopay_refused(desk):
    # rule: T09.R1
    desk.fails("autopay-failed ann --on 2026-01-10", 4)
    desk.fails("autopay-failed zed --on 2026-01-10", 3)


@pytest.mark.feature("T09")
def test_second_failure_takes_tenant_off(desk):
    # rule: T09.R2
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    desk.ok("autopay-failed ann --on 2026-01-10")
    assert desk.ok("autopay-failed ann --on 2026-01-11") == ["autopay failure 2 for ann", "autopay off for ann"]
    assert desk.ok("notes ann") == ["2026-01-11 | autopay removed after 2 failed charges"]
    desk.fails("autopay-failed ann --on 2026-01-12", 4)


@pytest.mark.feature("T01", "T09")
def test_removed_tenant_off_autopay_everywhere(desk):
    # rule: T09.R2
    # rule: T01.R4
    desk.ok("move-in B201 bob --on 2026-01-20 --insurance p2000")
    desk.ok("autopay bob --card 4242 --on 2026-01-20")
    desk.ok("autopay-failed bob --on 2026-01-21")
    desk.ok("autopay-failed bob --on 2026-01-22")
    assert desk.ok("tenant bob") == ["bob | Bob Baker | bob@example.com | -", "gate code 100002",
                                     "lease 1 | B201 | since 2026-01-20"]
    desk.ok("bill --month 2026-02")
    assert desk.ok("invoice 2")[1:4] == ["rent | 139.00", "insurance | 9.00", "total | 148.00"]
    assert desk.ok("autopay-run --on 2026-02-02") == ["autopay: 0 charges (0.00)"]
    desk.fails("autopay-off bob --on 2026-02-02", 4)


@pytest.mark.feature("T01", "T09")
def test_successful_run_resets_failures(desk):
    # rule: T09.R3
    # rule: T01.R3
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("autopay ann --card 4242 --on 2026-01-05")
    desk.ok("autopay-failed ann --on 2026-01-06")
    assert desk.ok("autopay-run --on 2026-01-07") == ["ann | 59.19", "autopay: 1 charges (59.19)"]
    assert desk.ok("autopay-failed ann --on 2026-01-08") == ["autopay failure 1 for ann"]


@pytest.mark.feature("T09")
def test_sign_up_again_after_removal(desk):
    # rule: T09.R2
    # rule: T01.R1
    desk.ok("autopay ann --card 4242 --on 2026-01-02")
    desk.ok("autopay-failed ann --on 2026-01-10")
    desk.ok("autopay-failed ann --on 2026-01-11")
    assert desk.ok("autopay ann --card 1111 --on 2026-01-12") == ["autopay on for ann (card ending 1111)"]
