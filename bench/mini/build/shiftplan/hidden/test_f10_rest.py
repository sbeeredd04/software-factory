"""F10: rest between days."""
import pytest
from conftest import reason_of

pytestmark = pytest.mark.feature("F10")


def test_close_then_open_refused(team):
    team.add_shift("mon-close", "2026-03-02", "14:00", "22:00")
    team.add_shift("tue-open", "2026-03-03", "06:00", "14:00")
    team.assign("mon-close", "Bo")
    assert reason_of(lambda: team.assign("tue-open", "Bo")) == "rest"


def test_order_of_placing_does_not_matter(team):
    team.add_shift("mon-close", "2026-03-02", "14:00", "22:00")
    team.add_shift("tue-open", "2026-03-03", "06:00", "14:00")
    team.assign("tue-open", "Bo")
    assert reason_of(lambda: team.assign("mon-close", "Bo")) == "rest"


def test_exactly_eleven_hours_is_fine(team):
    team.add_shift("mon-close", "2026-03-02", "14:00", "22:00")
    team.add_shift("tue", "2026-03-03", "09:00", "17:00")
    team.assign("mon-close", "Bo")
    team.assign("tue", "Bo")
    assert team.schedule("Bo") == ["mon-close", "tue"]


def test_same_day_split_shift_allowed(team):
    team.add_shift("early", "2026-03-02", "06:00", "10:00")
    team.add_shift("late", "2026-03-02", "12:00", "16:00")
    team.assign("early", "Bo")
    team.assign("late", "Bo")
    assert team.schedule("Bo") == ["early", "late"]
