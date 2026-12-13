"""F2: register members."""
import pytest

pytestmark = pytest.mark.feature("F2")


def test_register_confirms_id(lib):
    assert lib("add-member", "m1", "Rin Calloway") == (0, ["registered m1"])


def test_members_listed_by_id(lib):
    lib("add-member", "m2", "Odo Varga")
    lib("add-member", "m1", "Rin Calloway")
    assert lib("members") == (0, ["m1 | Rin Calloway", "m2 | Odo Varga"])


def test_no_members(lib):
    assert lib("members") == (0, ["no members"])


def test_duplicate_member_refused(lib):
    lib("add-member", "m1", "Rin Calloway")
    assert lib("add-member", "m1", "Odo Varga") == (2, [])
    assert lib("members") == (0, ["m1 | Rin Calloway"])


def test_blank_name_refused(lib):
    assert lib("add-member", "m1", " ") == (2, [])
