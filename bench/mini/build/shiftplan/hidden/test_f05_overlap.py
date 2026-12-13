"""F5: no double booking."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F5")


def test_overlap_refused(team):
    team.add_shift("a", "2026-03-02", "09:00", "13:00")
    team.add_shift("b", "2026-03-02", "12:30", "16:00")
    team.assign("a", "Bo")
    assert reason_of(lambda: team.assign("b", "Bo")) == "overlap"


def test_inside_another_shift_refused(team):
    team.add_shift("long", "2026-03-02", "08:00", "18:00")
    team.add_shift("short", "2026-03-02", "10:00", "11:00")
    team.assign("short", "Bo")
    assert reason_of(lambda: team.assign("long", "Bo")) == "overlap"


def test_back_to_back_allowed(team):
    team.add_shift("a", "2026-03-02", "09:00", "13:00")
    team.add_shift("b", "2026-03-02", "13:00", "17:00")
    team.assign("a", "Bo")
    team.assign("b", "Bo")
    assert team.schedule("Bo") == ["a", "b"]


def test_same_hours_other_day_allowed(team):
    team.add_shift("mon", "2026-03-02", "09:00", "17:00")
    team.add_shift("tue", "2026-03-03", "09:00", "17:00")
    team.assign("mon", "Bo")
    team.assign("tue", "Bo")
    assert team.schedule("Bo") == ["mon", "tue"]
