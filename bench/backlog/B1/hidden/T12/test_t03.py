"""T03 several gate codes per tenant."""
import pytest


@pytest.mark.feature("T03")
def test_existing_codes_still_open_the_gate(fixture):
    # rule: T03.R1
    assert fixture.ok("gate 100001 --on 2026-03-10") == ["open: ada-abbot"]
    assert fixture.ok("tenant ada-abbot")[1] == "gate code 100001"


@pytest.mark.feature("T03")
def test_existing_tenant_gets_a_second_code(fixture):
    # rule: T03.R1
    # rule: T03.R2
    line = fixture.ok("gate-code ada-abbot --label family --on 2026-03-10")[0]
    code = line.split()[2]
    assert line == f"gate code {code} (family) for ada-abbot"
    assert int(code) > 100048
    assert fixture.ok(f"gate {code} --on 2026-03-10") == ["open: ada-abbot"]
    assert fixture.ok("doctor") == ["ok"]


@pytest.mark.feature("T03")
def test_issue_code_from_the_tenant_sequence(desk):
    # rule: T03.R2
    assert desk.ok("gate-code ann --label family --on 2026-01-02") == ["gate code 100004 (family) for ann"]
    assert desk.ok("add-tenant dan 'Dan Dale' --email dan@example.com --on 2026-01-03") == [
        "tenant dan added with gate code 100005"]
    assert desk.ok("gate-code bob --label movers --on 2026-01-04") == ["gate code 100006 (movers) for bob"]


@pytest.mark.feature("T03")
def test_repeated_label_refused(desk):
    # rule: T03.R2
    desk.ok("gate-code ann --label family --on 2026-01-02")
    desk.fails("gate-code ann --label family --on 2026-01-02", 4)
    desk.fails("gate-code ann --label primary --on 2026-01-02", 4)
    assert desk.ok("gate-code bob --label family --on 2026-01-02") == ["gate code 100005 (family) for bob"]


@pytest.mark.feature("T03")
def test_gate_code_for_unknown_tenant(desk):
    # rule: T03.R2
    # seed: lockbay/services/tenants.py
    desk.fails("gate-code zed --label family --on 2026-01-02", 3)


@pytest.mark.feature("T03")
def test_extra_code_answers_like_the_tenant_code(desk):
    # rule: T03.R3
    desk.ok("gate-code bob --label family --on 2026-01-02")
    assert desk.ok("gate 100004 --on 2026-01-03") == ["denied: no active lease"]
    desk.ok("move-in A101 bob --on 2026-01-05")
    desk.ok("pay bob 59.19 --on 2026-01-05")
    assert desk.ok("gate 100004 --on 2026-01-06") == ["open: bob"]
    assert desk.ok("gate-log") == ["2026-01-03 | 100004 | denied: no active lease", "2026-01-06 | 100004 | open: bob"]


@pytest.mark.feature("T03")
def test_extra_code_locked_out_with_the_tenant(desk):
    # rule: T03.R3
    # seed: lockbay/services/gate.py
    desk.ok("move-in A101 bob --on 2026-01-05")
    desk.ok("gate-code bob --label family --on 2026-01-05")
    assert desk.ok("gate 100002 --on 2026-02-10") == ["denied: overlocked"]
    assert desk.ok("gate 100004 --on 2026-02-10") == ["denied: overlocked"]


@pytest.mark.feature("T03")
def test_revoke_code(desk):
    # rule: T03.R4
    desk.ok("move-in A101 ann --on 2026-01-05")
    desk.ok("pay ann 59.19 --on 2026-01-05")
    desk.ok("gate-code ann --label family --on 2026-01-05")
    assert desk.ok("revoke-code 100004 --on 2026-01-06") == ["gate code 100004 revoked"]
    assert desk.ok("gate 100004 --on 2026-01-07") == ["denied: revoked code"]
    assert desk.ok("gate 100001 --on 2026-01-07") == ["open: ann"]


@pytest.mark.feature("T03")
def test_revoke_twice_or_unknown(desk):
    # rule: T03.R4
    desk.ok("gate-code ann --label family --on 2026-01-05")
    desk.ok("revoke-code 100004 --on 2026-01-06")
    desk.fails("revoke-code 100004 --on 2026-01-06", 4)
    desk.fails("revoke-code 999999 --on 2026-01-06", 3)


@pytest.mark.feature("T03")
def test_revoked_primary_code(desk):
    # rule: T03.R4
    desk.ok("revoke-code 100002 --on 2026-01-06")
    assert desk.ok("gate 100002 --on 2026-01-07") == ["denied: revoked code"]


@pytest.mark.feature("T03")
def test_revoked_label_can_be_used_again_and_codes_never_reused(desk):
    # rule: T03.R2
    # rule: T03.R4
    desk.ok("gate-code ann --label family --on 2026-01-05")
    desk.ok("revoke-code 100004 --on 2026-01-06")
    assert desk.ok("gate-code ann --label family --on 2026-01-07") == ["gate code 100005 (family) for ann"]


@pytest.mark.feature("T03")
def test_tenant_lists_live_codes(desk):
    # rule: T03.R5
    desk.ok("gate-code ann --label family --on 2026-01-05")
    desk.ok("gate-code ann --label movers --on 2026-01-05")
    desk.ok("revoke-code 100005 --on 2026-01-06")
    assert desk.ok("tenant ann") == ["ann | Ann Archer | ann@example.com | 555-0101", "gate code 100001",
                                     "gate code 100004 (family)"]


@pytest.mark.feature("T03")
def test_vendor_code_may_not_equal_any_tenant_code(desk):
    # rule: T03.R6
    desk.ok("gate-code ann --label family --on 2026-01-05")
    desk.fails("vendor-code 100004 Movers --from 2026-01-06 --until 2026-01-07 --on 2026-01-05", 4)
    desk.ok("revoke-code 100004 --on 2026-01-06")
    desk.fails("vendor-code 100004 Movers --from 2026-01-06 --until 2026-01-07 --on 2026-01-06", 4)
    assert desk.ok("vendor-code 555555 Movers --from 2026-01-06 --until 2026-01-07 --on 2026-01-06") == [
        "vendor code 555555 for Movers from 2026-01-06 to 2026-01-07"]


@pytest.mark.feature("S02", "T03")
def test_merged_tenant_codes_stop_working(desk):
    # seed: lockbay/services/merge.py
    # rule: T03.R3
    desk.ok("move-in A101 bob --on 2026-01-05")
    desk.ok("pay bob 59.19 --on 2026-01-05")
    desk.ok("gate-code bob --label family --on 2026-01-05")
    assert desk.ok("merge-tenants ann bob --on 2026-01-06")[0].startswith("merged bob into ann")
    assert desk.ok("gate 100002 --on 2026-01-07") == ["denied: unknown code"]
    assert desk.ok("gate 100004 --on 2026-01-07")[0].startswith("denied: ")
    assert desk.ok("gate 100001 --on 2026-01-07") == ["open: ann"]
