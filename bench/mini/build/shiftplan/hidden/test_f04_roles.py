"""F4: roles."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F4")


def test_missing_role_refused(team):
    team.add_shift("till", "2026-03-02", "09:00", "17:00", role="till")
    assert reason_of(lambda: team.assign("till", "Bo")) == "role"
    assert team.assigned("till") == []


def test_person_with_role_accepted(team):
    team.add_shift("lift", "2026-03-02", "09:00", "17:00", role="forklift")
    team.assign("lift", "Cy")
    assert team.assigned("lift") == ["Cy"]
    assert reason_of(lambda: team.assign("lift", "Ana")) == "full"


def test_shift_without_role_takes_anyone(team):
    team.add_shift("floor", "2026-03-02", "09:00", "17:00", needed=3)
    for name in ("Ana", "Bo", "Cy"):
        team.assign("floor", name)
    assert team.assigned("floor") == ["Ana", "Bo", "Cy"]
