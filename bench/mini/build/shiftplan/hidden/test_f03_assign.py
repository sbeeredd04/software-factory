"""F3: putting people on shifts."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F3")


def test_assign_and_list(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00", needed=2)
    team.assign("s1", "Bo")
    team.assign("s1", "Ana")
    assert team.assigned("s1") == ["Bo", "Ana"]


def test_schedule_in_time_order(team):
    team.add_shift("wed", "2026-03-04", "09:00", "17:00")
    team.add_shift("mon", "2026-03-02", "09:00", "17:00")
    team.assign("wed", "Bo")
    team.assign("mon", "Bo")
    assert team.schedule("Bo") == ["mon", "wed"]
    assert team.schedule("Ana") == []


def test_full_shift_refused(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00")
    team.assign("s1", "Ana")
    assert reason_of(lambda: team.assign("s1", "Bo")) == "full"
    assert team.assigned("s1") == ["Ana"]


def test_same_person_twice_refused(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00", needed=3)
    team.assign("s1", "Ana")
    assert reason_of(lambda: team.assign("s1", "Ana")) == "duplicate"


def test_duplicate_reported_before_full(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00")
    team.assign("s1", "Ana")
    assert reason_of(lambda: team.assign("s1", "Ana")) == "duplicate"


def test_unassign_frees_the_place(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00")
    team.assign("s1", "Ana")
    team.unassign("s1", "Ana")
    team.assign("s1", "Bo")
    assert team.assigned("s1") == ["Bo"]


def test_unknown_names(team):
    team.add_shift("s1", "2026-03-02", "09:00", "17:00")
    with pytest.raises(KeyError):
        team.assign("s1", "Zed")
    with pytest.raises(KeyError):
        team.assign("nope", "Ana")
    with pytest.raises(KeyError):
        team.unassign("s1", "Ana")
