"""T11 find a tenant."""
import pytest


@pytest.mark.feature("T11")
def test_find_by_phone(desk):
    # rule: T11.R1
    assert desk.ok("find-tenant 555-01") == ["ann | Ann Archer | ann@example.com | 555-0101",
                                             "cy | Cy Cole | cy@example.com | 555-0103"]


@pytest.mark.feature("T11")
def test_find_ignores_case(desk):
    # rule: T11.R1
    assert desk.ok("find-tenant BAKER") == ["bob | Bob Baker | bob@example.com | -"]
    assert desk.ok("find-tenant Example.COM") == ["ann | Ann Archer | ann@example.com | 555-0101",
                                                  "bob | Bob Baker | bob@example.com | -",
                                                  "cy | Cy Cole | cy@example.com | 555-0103"]


@pytest.mark.feature("T11")
def test_find_by_id_and_email(desk):
    # rule: T11.R1
    assert desk.ok("find-tenant cy") == ["cy | Cy Cole | cy@example.com | 555-0103"]
    assert desk.ok("find-tenant ann@") == ["ann | Ann Archer | ann@example.com | 555-0101"]


@pytest.mark.feature("T11")
def test_find_needs_two_characters(desk):
    # rule: T11.R2
    desk.fails("find-tenant a", 2)
    desk.fails("find-tenant ' b '", 2)
    assert desk.ok("find-tenant ' bo '") == ["bob | Bob Baker | bob@example.com | -"]


@pytest.mark.feature("T11")
def test_find_nothing(desk):
    # rule: T11.R3
    assert desk.ok("find-tenant zz") == ["no matches"]


@pytest.mark.feature("T11")
def test_find_in_fixture(fixture):
    # rule: T11.R1
    assert fixture.ok("find-tenant 'ada abbot'") == ["ada-abbot | Ada Abbot | ada.abbot@example.com | 555-1037"]
